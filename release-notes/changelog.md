---
title: "Metel Language Changelog"
---

# Changelog

## v0.17.0

**Released 2026-12-15.** A staged release of five stages: Row visibility and named records, Function types, Unconditional
derivation, Move check default-on and Pipelines. Structs are the one named record type, and their rows are what row bounds see. A
written function type is a callable object over the aspects `Call`, `CallMut` and `CallOnce`. A closure literal infers `once` and
`var`. Free functions are no longer overloaded, and calls gain default parameters, construction by call, `Self::f` and `T::f`,
pipelines and composition. `derives` is unconditional unless it asks for a computed condition, and the move check is on by default,
as an analysis. Most changes are breaking; each entry below names its migration.

**Breaking changes:**

- A type path names only an associated function (metel-core#2356). `Square::side`, where `side` takes `&self`, is
  now `T0003` whether it is called with the receiver as its first argument (`Square::side(&sq)`) or taken as a
  function value; call the method on a value, `sq.side()`. Before, the value was accepted and the call failed with
  `T0001` or an internal error (`I0007`).
- Move checking is on by default (metel-core#267). A program that uses a value after moving it is now rejected
  with `T0019` without `--move-check`; before, the check ran only when asked. `metel --no-move-check` turns it
  off, and `--move-check` is still accepted. The checker is an analysis for now: values are still copied at run
  time, and its known gaps are listed in `LIMIT-MOVE-CHECK-003`.
- `Drop` is renamed `Deinit`, and its method is `fun deinit(self)`, taking the value by value (RFC-0284, metel-core#2414).
  Write `extend File: Deinit { fun deinit(self) { } }` for `extend File: Drop { fun drop(&var self) { } }`, and
  `T: !Deinit` for `T: !Drop`. `deinit` is never called by name: `x.deinit()` on a type that implements `Deinit` is
  `T0050`. An aspect of a program's own named `Drop` or `Deinit` is an ordinary aspect. A non-empty `deinit` body is
  still rejected until destructor invocation lands (metel-core#261).
- Free functions are no longer overloaded (metel-core#2344). Two `fun`s of one name in one module or one block are a
  duplicate declaration (`T0037`), whatever their parameters; before, they formed an overload set and a call picked
  one by its argument types. The standard `assert(cond, msg)` is now `assert_msg(cond, msg)`; `assert(cond)` is
  unchanged. To keep one name for several types, put the per-type behaviour in an aspect and call it from a generic
  function with a bound:

  ```metel
  aspect Describe {
      fun describe(self) -> String;
  }

  extend i64: Describe {
      fun describe(self) -> String { "int" }
  }

  extend String: Describe {
      fun describe(self) -> String { "text" }
  }

  fun describe<T: Describe>(value: T) -> String { value.describe() }
  ```

  Otherwise give the functions two names, such as `area_of_rectangle` and `area_of_square`.

- A closure literal that consumes a capture is `once`, and one that writes a capture is `var`, whether or not the
  qualifier is written (RFC-0262, metel-core#2389). Consuming covers calling a method that takes `self` on a non-`Copy`
  capture, binding one in a `match`, moving a field out of one, passing one as a keyword argument, listing one by value
  in a nested closure (metel-core#2300, #2295) and calling a captured `once` function; writing covers calling a captured
  `var` function (metel-core#2293) and a `[&var x]` capture. Such closures were accepted as reusable before. Calling a
  `once` closure twice is now `T0019`, and passing it where a reusable `fun(..)` is expected is `T0001`, naming the
  capture it consumes: write the slot as `once fun(..)`, or stop consuming the capture. `once` and `var` on a literal are
  still accepted and assert the capability.

- A `once` function cannot be called through `&` or `&var`, or while captured by reference (metel-core#2294). Such
  calls were accepted any number of times. Pass or capture the function by value.

- Write function types as `fun(T): U` (RFC-0240, metel-core#2272). Prefix qualifiers
  precede `fun`, as in `copy fun(i64): i64`. Write `()` for a unit result. Function
  declarations and explicit closure return annotations still use `->`.

- The `record` declaration is retired (RFC-0243, `metel-core#2138`). `record X { … }` is a parse error that asks for
  `struct X { pub … }`, and for a row binder `<..R>` in place of a `record`-kinded parameter. The repository's own
  sources, fixtures and documentation were rewritten by hand; no migration tool ships.
- Row bounds see a type's public row, the same in every module (RFC-0243). A struct meets a row bound through its
  `pub` fields, and a private field never counts, even in the struct's own module; a residual meets one through its
  present public fields, and any other type through an empty row. An exact bound constrains only the public row,
  so a public field is part of a struct's interface. `T0012` names the public row it checked.
- A migrated record no longer matches std's row impls for anonymous records. Restore what it used:

  | Lost | Remedy on the struct |
  |---|---|
  | `Display` | a handwritten `extend X: Display { … }` |
  | `Clone` | `derives Clone`, or a handwritten `extend<..R> X<R>: Clone where R: Clone` when fields depend on the row |
  | `Copy` | `copy struct` |

  Any user impl written for a row (`extend<..R> .{ R }: A`) stops applying to it the same way.
- Converting a struct to an anonymous record is written: an owned spread, `.{ ..s }`. A struct passed to a
  `.{ .x: T, R }` parameter, assigned to an anonymous-record annotation or returned as one is an error; a borrowed
  row view, `&.{ … R }`, takes anonymous records only, so read a struct through a bounded `&T` instead.
- The rest of a record pattern over a struct keeps the brand: in `let .{ .x, ..rest } := s`, `rest` is a residual of
  `s`'s type, not an anonymous record, so it no longer reaches anonymous-record impls. Convert it with `.{ ..rest }`.
  A record pattern decomposes a struct only where every field is accessible (`T0009` outside its module otherwise).
- `pub` on a field of a private struct is no longer reported as inert: it puts the field in the struct's row.

- A closure that moves anything out of a capture it holds by value is `once`, whatever expression moves it, including `?`
  on a capture (metel-core#2303).
- A module's types and values share one namespace (RFC-0100, metel-core#2198). A struct, enum, aspect or type alias and a
  function or module-level binding of one name are a duplicate declaration (`T0037`), and two explicit imports of one name
  conflict (`T0011`) whichever namespace each is in. Rename one of them.
- A struct or enum variant is built by call outside its type's own `extend` blocks (RFC-0100, metel-core#2199, #2200,
  #2201): `Point(x = 1, y = 2)` or `Point(1, 2)`, and `Shape::Circle(r = 2.0)`, with the argument rules of a function
  call. The brace literal `Point { x = 1, y = 2 }` is legal only inside `extend Point` blocks; elsewhere it is `T0048`,
  and a field-less one (`Empty {}`, `Flag::On {}`) too (metel-core#2218). A zero-field struct is `Empty()`: its bare name
  builds nothing and is `T0003` (metel-core#2220). A bare unit variant (`Flag::On`) is unchanged.
- The `record` generic parameter kind is retired (RFC-0254, metel-core#2224). A parameter's kind follows its use:
  `<T: .{ .x: i64, .. }>` for a row bound, `..T` for the row of an ordinary parameter, and the row binder `<..R>` for a
  row (RFC-0208, metel-core#2167). `record T` is a parse error that names these forms.
- A bare `derives A` is unconditional: it is `T0046` when a field lacks `A` for some instantiation (RFC-0244,
  metel-core#2153). Write `derives A(..)` to compute the condition from the fields, or `derives A(T)` to state it. The
  `copy` keyword is `derives Clone, Copy` with no condition; `copy?`, `copy(T)` and `copy()` are parse errors that name
  `derives Clone(..), Copy(..)`.

**Features:**

- Row binders and universal row extraction (RFC-0208, RFC-0254, metel-core#2167, #2224). `<..R>` binds a row, and
  `.{ R }`, `.{ .x: f64, R }` and `Handle.{ .fd, R }` use it. `..T` extracts the public row of any type parameter, a
  field-wise bound is written `where ..T: Display`, and a row argument may name a type's row, `Packet<..Point>`
  (metel-core#2472). A struct or residual value is spread into an anonymous record with `.{ ..s }`.
- Residuals of instantiated generic types (RFC-0253, metel-core#2225): `Box<String>.{ .value }` keeps the type
  arguments, a generic alias such as `type Value<T> := Box<T>.{ .value }` expands to one, and an inferred residual may
  be elided.
- A user type that implements a callable aspect is stored in a slot of a written function type by the ordinary `dyn`
  coercion (RFC-0232, metel-core#2287), including over a row parameter (metel-core#2364). A nested function type widens
  by variance (metel-core#2159).
- `copy` in a closure literal's prefix, `[x] copy |y| ...`, asserts that every capture is `Copy` (metel-core#2175).
- Named capture initializers (RFC-0273, metel-core#2406): `[n = items.len()]` captures the value of an expression,
  evaluated once when the closure is created, in the order written.
- Function composition (RFC-0258, metel-core#2346): `f >-> g` is a function that calls `f` and passes its result to
  `g`; a `?` after a stage unwraps its result first. A chain is one closure, so its operands evaluate once, when the
  chain is.
- Calls through `Self` and type parameters (RFC-0282, metel-core#2358): `Self::make(..)` in an aspect's default body
  and `T::make(..)` in a generic function call the function the implementing type provides, with the bound's
  associated types substituted (metel-core#2535).
- Aspects with type arguments (RFC-0228): a path call through several implementations of one aspect picks the one its
  arguments fit (metel-core#2276), a negative implementation removes only the instance it names (metel-core#2061), a
  projection through a bound resolves in the implementation the bound names (metel-core#2063), and an aspect object
  dispatches through the exact instance it was made from (metel-core#2062).

- A method that takes `self` by value no longer keeps its aspect from being used as `dyn Aspect` (RFC-0285,
  metel-core#2418). On an owned object the call consumes it; through `&dyn Aspect` or `&var dyn Aspect` it moves out of
  a reference and is rejected (`T0019`). `dyn Deinit` is object-safe by this rule.
- An aspect may declare a row binder, `aspect Op<..Args, Ret>` (metel-core#2136). In its methods `.{ Args }` is
  the record an implementation gives; an implementation writes that record, or a row binder of its own, and nothing
  else. Other spellings of the row in an aspect, and bounds on an aspect's row binder, are rejected.
- A super-aspect entry may name the required aspect's arguments, as in `aspect Mut<..Args, Ret> requires Op<Args, Ret>`
  (metel-core#2136). An implementation of the declaring aspect needs the implementation at those arguments, and a bound
  or a `dyn` object of the declaring aspect proves it.
- `std::core` declares the callable aspects `CallOnce`, `CallMut` and `Call` (RFC-0161, metel-core#2136). A user type
  implements them, a bound on one proves those it requires, and their methods are called by name. Closures and named
  functions implement the ones their qualifiers allow, so they satisfy callable bounds. A call `e(args)` on a value of
  a user type, or through a callable bound, goes through the strongest callable aspect known for it, with an `&var`
  argument reborrowed (metel-core#2136).

- Pipelines pass a value forward through written calls (RFC 0204, metel-core#2265).
  `x |> f(a)` supplies `x` as the first positional argument. The pipeline input evaluates
  before the stage receiver and arguments. Write `raw |> parse()? |> process()` to
  propagate a parse failure before the next stage runs.

- Default parameter values (RFC-0248, metel-core#2352). A parameter declares one after its type,
  `fun pad(text: String, width: i64 := 8)`, and a call applies the defaults only by ending with a bare `..`:
  `pad("x", ..)`, `pad("x", width = 4, ..)`. Without `..` every parameter is written, and the arity error (T0004)
  suggests `..` when each missing parameter has a default. A default may read earlier parameters and is evaluated at
  each call that needs it, after the written arguments. New code T0049: a default on a closure parameter or in an
  aspect implementation; an aspect method's or aspect function's defaults are declared on the aspect and apply
  through a concrete receiver, a bound or a `dyn` object. Local functions now take keyword arguments too.

**Bug fixes:**

- Under `--move-check`, a named function stored in a slot of a move-only function type, such as
  `var f: fun(i64): i64 := inc`, no longer counts as moving `inc` (metel-core#2365): its next use was `T0019`.
- Under `--move-check`, an owned `dyn` value in a generic body is decided instead of `T0047` (metel-core#2370): an
  aspect object is never `Copy`, so reusing one is `T0019`, and calling `call_once` on an owned callable object
  passes. A closure without a capture list that captures a non-`Copy` value in a generic body is `T0026`, as in a
  non-generic one.
- `--move-check` analyses more generic bodies instead of reporting `I0011`: a match whose tuple arms nest variant or
  boolean patterns (metel-core#2090), closure literals in an array of a written function type (metel-core#2306), an
  enum variant built with a closure (metel-core#2307), a bound naming a generic struct as an aspect argument
  (`F: Op<B<i64>>`, metel-core#2310), `?` whose error converts through `From` (metel-core#1770), including into a type
  parameter (`E: From<E1>`, metel-core#2431), a non-`Copy` field moved out of a temporary (`mk(c).s`, metel-core#1771),
  a struct or enum holding a closure passed to a generic function (metel-core#2425), a bound array of closures
  flowing to an array of a written function type (metel-core#2430), and a `for` loop over any iterable other than an
  array: a `List`, a `Range` or a user `Iterable` binds the owned element `next` yields (metel-core#2450). A match over a tuple built in its scrutinee no longer reports
  its elements moved twice (`T0019`) in a generic body.
- The move checker now sees through a `dyn Aspect` receiver (metel-core#2418): a by-value method called on an object moves it,
  so a second use is `T0019`, and a call through a reference to an object is a move out of a reference.
- A shared reference is no longer accepted where an exclusive one is required, which let a program write to an
  immutable `let` or fail at run time. A `&var T` is still usable as `&T`, and branches, match arms and array
  elements that mix the two now have the shared type. A function that takes `&T` is usable where one taking `&var T`
  is expected. A generic type argument goes from `&var T` to `&T` only where the type holds it by value (metel-core#2326,
  metel-core#2337).
- An aspect argument that nothing else in a call determines no longer skips the check of its bound: a type with one
  instance has to match it, and bounds that share the argument have to agree (metel-core#2327).
- A reference to a named function, such as `&inc`, no longer fails at run time (metel-core#2328).
- A reference to a field can be passed to a generic function with a bound; it failed at run time before
  (metel-core#2329).

- A conditional implementation gives a type its aspect only when the aspect arguments its `where` clause names are
  implemented, through a generic bound and a `dyn` object too (metel-core#2320). Before, such a program type-checked
  and could fail at run time.

- A parameter bounded by one aspect more than once, as in `X: Op<i64> + Op<String>`, needs every one of those
  implementations at a call (metel-core#2317). Before, only one of the bounds was checked.

- The aspect arguments of a bound are enforced on method bounds, on `extend` block `where` clauses and through
  conditional implementations, including the arguments their own conditions name (metel-core#2309). Before, these
  programs type-checked and could fail at run time.

- Implementations of one aspect at record, array or generic-type arguments are told apart (metel-core#2308).
  A bound at such an argument is enforced and selects the implementation it names, and a
  direct call with two candidates is `T0013`. Before, the call could run another implementation and fail at run time.
  An implementation such as `extend<T> W<T>: Op<T>` now satisfies a bound at the instantiated argument.

- Aspect objects retain the implementation selected for the exact aspect instance,
  including when one type implements the same aspect with different arguments.
  Erasure preserves nominal aspect identity and borrow permissions. Calls use
  the erased interface through generic helpers as well as direct calls, and
  mutable calls update the original payload through fields and borrows
  (metel-core#2062, #2188, #2189, #2190, #2191, #2192, #2193).

- An ordinary type parameter `T` can no longer be returned as `.{ ..T }`, even when `T` has a structural bound.
  A value already typed as the anonymous record of a row binder can still pass through unchanged (`metel-core#2246`).

- Local declaration clauses now apply in nested blocks, including `copy struct`, `derives Clone` and colon-list grants.
  A shadowing type receives its own grants. Nested declarations and their generated impls follow the same clause
  and overlap checks as module declarations (`metel-core#2243`).

- A closure can restore moved-out fields of an anonymous record it captures by value, even when the captured row
  is empty. The closure keeps the original field types and starts with the current row, including when its body is
  reconstructed at a polymorphic call. An explicit clone capture leaves the source available (`metel-core#2244`).

- A nominal impl with `where R: Clone` can call `clone()` on an anonymous field of type `.{ R }` or
  `.{ .label: T, R }` when the fixed fields also implement `Clone`. Generic method signatures now retain the
  instantiated type for `Self`. Derivations preserve row arguments when their flows are independent of the row
  (`metel-core#2245`).

- Methods can use their enclosing `extend` block's row binders in parameter types, return types
  and `where` clauses. An owned, shared or mutable argument using the receiver's row binder
  must match the row inferred from the receiver (`metel-core#2227`).

- Constructing a generic struct from an anonymous field of type `.{ R }` preserves its row binder.
  This also works for fixed prefixes, nested generic fields and enum payloads (`metel-core#2232`).

- A method's type or row parameter can shadow an enclosing generic of the same name.
  Its signature and body use the method binder, while `Self` and the receiver keep the enclosing
  target's arguments (`metel-core#2254`).

- Std passes its own move check, without an exemption (metel-core#2345).
- A `match` in a generic body is checked for exhaustiveness at the definition, not at each instantiation
  (metel-core#2429).
- An inherent function is found before an aspect's function of the same name, in the checker and at run time
  (metel-core#2478, #2479). A bound restated on an inherent `extend` is one bound, not an ambiguity (metel-core#2533).
- A method through a bound on a generic target runs the implementation the bound names (metel-core#2488). A negative
  implementation conflicts with a super-aspect requirement only at the arguments it names (metel-core#2531).
- Associated-type equalities are checked at a method call and in a generic body at its definition, and one may fix a
  type parameter at a call (metel-core#2288, #2504, #2505).
- A `for` loop over a parameter bounded by `Iterable<T>` iterates its `T` (metel-core#2449), and a native method reads
  through a borrow of an element (metel-core#2448).
- An imported struct keeps its row parameters (metel-core#2495); spreading a row parameter with named fields keeps them
  (metel-core#2473); `where R: Copy` on an open-row tail survives generalization (metel-core#2469); moving a
  type-parameter field out of an instantiated generic struct narrows it (metel-core#2470).
- `Self` in a nested function or closure annotation is the implementing type (metel-core#2483), and a call passes a
  type parameter that carries evidence into the rebuilt generic body (metel-core#2482).
- A capture held by reference cannot be moved out of or written through, and a conditional of closures joins its
  arms' capabilities (metel-core#2386, #2387, #2388). A reference into an enclosing closure's environment held in an
  aggregate is rejected (metel-core#2506). A module-level name in a capture list is `T0026` instead of `I0003` at run
  time (metel-core#2397).

**Known limits:**

- Inside a generic function, a closure parameter must have a written type (`T0002`, metel-core#2513); inferring it is
  metel-core#2528. For the same reason a `>->` chain inside an `extend` method or a generic function whose first
  operand's parameter types are not written is `T0002` (metel-core#2409).
- `Self` under a generic target is not usable in a nested local function (metel-core#2498).
- A generic associated function used as a value (`apply(Meter::of)`) type-checks and then fails with `I0001`
  (metel-core#2543), as in v0.16.0.
- Aspect-qualified calls (RFC-0259) are specified but not implemented (metel-core#2278).
- The move check is an analysis: values are still copied at run time, and its gaps are listed in `LIMIT-MOVE-CHECK-003`.
  A non-empty `deinit` body is rejected until destructors run (metel-core#261).

**Feature-interaction coverage:**

<!-- feature-matrix:start -->
**Feature-interaction coverage for v0.17.0** (16 new features, a registry of 117). A pair has evidence when a fixture cites a rule of each feature.

*New features against each other*

| Tier | Pairs | With evidence | Covered | Partial | Open | Mean rule coverage |
|---|---:|---:|---:|---:|---:|---:|
| A (same subsystem) | 41 | 41 (100%) | 1 | 40 | 0 | 46.2% |
| B (adjacent) | 7 | 7 (100%) | 0 | 7 | 0 | 61.1% |
| C (other) | 72 | 29 (40%) | 2 | 27 | 43 | 18.8% |
| **All** | 120 | 77 (64%) | 3 | 74 | 43 | 30.6% |

*New features against older ones*

| Tier | Pairs | With evidence | Covered | Partial | Open | Mean rule coverage |
|---|---:|---:|---:|---:|---:|---:|
| A (same subsystem) | 282 | 278 (99%) | 18 | 260 | 0 | 53.5% |
| B (adjacent) | 240 | 44 (18%) | 3 | 41 | 196 | 7.6% |
| C (other) | 1094 | 230 (21%) | 9 | 221 | 864 | 8.9% |
| **All** | 1616 | 552 (34%) | 30 | 522 | 1060 | 16.4% |

Rules owned by the new features: 83, cited by at least one fixture: 83 (100%).
Release gate: **PASS**. Open Tier A cells: 0, partial: 300, bulk-deferred: 0. No gate violations.
<!-- feature-matrix:end -->

**Conformance:**

How much of the spec the implementation runs: 589 rules.

| State | Rules | Meaning |
|---|---:|---|
| runs | 564 | a fixture that runs cites it |
| pending | 24 | not yet; an issue tracks it (a Pending marker or a `pending:` fixture) |
| limited | 1 | a Gap or Limitation record says why not |
| unrouted | 0 | no fixture and no marker |

Rules new since v0.16.0: 90, of which 0 unrouted.

## v0.16.0

**Released 2026-11-20.** The surface stage "Call and record syntax" (`metel-core#1869`), the settlement of `Copy` and `Clone`, and
the move of tuples and the unit type onto rows. The release changes how a declaration is spelled, how a value is assigned, how a call
passes its arguments, how a record, a tuple and a row are written and matched, and how `Copy` is granted and `Clone` is derived. Most
of the language-visible changes are breaking spelling changes with a mechanical migration, and the repository's own sources,
fixtures and documentation were migrated with parser-driven tools.

**Breaking changes:**

- The visibility keyword is `pub` (RFC-0218, `metel-core#1850`). `public` is a reserved legacy spelling and a
  plain parse error. Migrate with a token rewrite of `public` to `pub` before `fun`, `struct`, `enum`, `aspect`,
  `record`, `type` and a field.
- Plain reassignment is `=` and assignment is a statement (RFC-0183, `metel-core#1852`). `x := e;` where `x` is
  not being declared is a parse error; `:=` only introduces a name (`let`, `var`, record-pattern declarations,
  `type`). An assignment is written as a block statement ending in `;`, as a match-arm body or in a `for`
  header's init and update clauses; it is not an operand, argument, initializer, condition, closure body or block
  tail, so a block ending in an assignment needs its `;` and a closure that assigns is
  `|v| { total = v; }`. Migrate with `metel-frontend/examples/assign_migrate`, run under the old grammar.

- A label of a row is written `.name` (RFC-0221, `metel-core#1863`): in an anonymous record literal, pattern,
  type and row bound and in a projection list, `.{ .x = 1, .y }`, `.{ .x: i64, ..R }`, `Handle.{ .fd, ..R }`. A bare
  field there is a parse error, and a pun of a numeric label is an error. Migrate with `label_migrate`.
- An anonymous record starts with `.{` (RFC-0225, `metel-core#1943`, `#1949`): the value `.{ .x = 0 }`, the type
  `.{ .x: i64 }`, a record pattern, an open record type, a row bound and a row equation all open with the dot, and the
  closing delimiter stays `}`, so a record is never mistaken for a block. A plain `{ .x = 0 }` in those positions is a parse error
  that says to insert the `.`. The repository's own sources, fixtures and documentation were migrated with a parser-driven tool.
- `aspect`, `extends` and `public` are now reserved words (`metel-core#1876`): the keyword rule matched a keyword
  that is a prefix of another first, so they had parsed as identifiers.
- The `From::from` parameter of the aspect and its impls is named `value` (`metel-core#1859`), so impls repeat the
  aspect's parameter names (T0042).

**New features:**

- Keyword arguments at every call (RFC-0223, `metel-core#1857`, `#1858`): `connect("db", port = 5432)` binds by
  name for free functions, methods, associated functions, aspect methods, and overloads. Positional
  arguments come first, every parameter is bound once, a call through a function value is positional only, and
  arguments evaluate in the order written. New codes: T0039 (keyword binds no free parameter), T0040 (positional
  after keyword), T0041 (keyword in a call through a function value), T0042 (impl parameter name differs from the
  aspect's).
- Row-bound entries may be negative (RFC-0189, `metel-core#1866`): `.{ .path: String, !.token, !.session: u64, .. }`.
  The whole-row `!{ .. }` is sugar for the entry form. New code T0043 (invalid row-bound entry).
- A record literal that spreads a record may replace a field the spread's row proves present (RFC-0191,
  `metel-core#1867`): `.{ ..s, .a = 10 }`.

**Tuples, records and patterns (RFC-0151, RFC-0231, RFC-0219):**

- A tuple is a row of integer labels (RFC-0151, `metel-core#2029`, `#2030`, `#2032`): `(A, B)`, `(a, b)`, `(p, q)` and `t.0` are
  notation for the closed row `.{ .0: A, .1: B }`, its value, its pattern and field access on the label `.0`. The separate tuple
  type is gone, with its own `Copy` and `Clone` rules: a tuple is `Display`, `Clone` and `Copy` through the row impls. A closed row
  whose labels are exactly `0 .. N-1` prints as a tuple. `r.0` is field access on a record, a residual, a row extension and a
  row-bounded type parameter, and a row may mix integer and identifier labels. Fields are ordered by label, integer labels first
  in numeric order, so `.2` comes before `.10`.
- Tuple forms (`metel-core#2022`, `#2023`, `#2038`): a trailing comma makes a one-element tuple in an expression, a type and a pattern
  (`(a,)`, `(A,)`), and without it the parentheses group (`(T)` is `T`). The empty tuple pattern `()` is accepted in declarations and
  match arms, and a tuple pattern is accepted in `let`, `var` and `let var`, so `var (a, b) := t;` binds mutable names.
- A record pattern entry may bind a row label to a different name: `.label: name`, beside the pun `.label` and the discard
  `.label: _` (RFC-0151, `metel-core#2030`). Any pattern may follow the colon (`metel-core#2035`), and a struct or bare variant
  there is resolved against the field's type (`metel-core#2053`, `#2054`). A record pattern is irrefutable when its sub-patterns are,
  so a declaration rejects a refutable one (T0008), and a `match` over a record, a tuple included, is checked as a pattern matrix:
  arms with refutable sub-patterns cover a type together (`metel-core#2040`, `#2041`, `#2042`).
- `()` is the empty closed row `.{}` (RFC-0231, `metel-core#2024`, `#2026`): one type and one value, with no separate unit type.
  `extend (): A` is accepted as a spelling of `extend .{}: A`, and writing both is T0015. An anonymous record prints as its source form.
- The `copy` function-type qualifier (RFC-0219, `metel-core#2049`, `#2050`): `copy |T| -> U` is a written function type whose
  values are copyable, and it combines with `once` and `var` in any order. A slot of that type, whether a call argument, an annotated
  binding, a return, a block or branch tail, a struct field or an array element, takes only a function value proved copyable. A
  move-only value there is T0001, and the message says what makes a function value copyable. `copy` before a closure literal is
  a parse error (P0001): whether a closure is copyable is derived from its captures, and the qualifier is how a function type
  asks for it.

**Copy and Clone (RFC-0206, RFC-0207, RFC-0212, RFC-0213):**

- **Breaking:** `Copy` is granted in a type's declaration. `extend T: Copy;` for a struct, enum or record is an error
  (T0045) with a fix-it: write `copy struct T { .. }` (or `struct T derives Copy`). There is no deprecation window
  (`metel-core#1806`). A conditional or specialised user `Copy` impl (`extend<T> W<T>: Copy where ..`) can no longer be
  written; `copy struct W<T>` is `Copy` when `T` is.
- Declaration clauses and class keywords (RFC-0207): a struct, enum or record may carry a colon list of `declared`
  marker aspects (`struct Ticket: Validated`) and a `derives` clause (`struct Doc derives Clone`); `copy` before the
  keyword is `derives Clone, Copy`, and may state the flow of both, `copy(T) struct W<T>` (RFC-0239, `metel-core#2072`);
  `linear` is reserved. New codes: T0046 (invalid clause entry); an unknown aspect is T0003.
- **Breaking:** a `derives` entry may carry arguments, the flow of a field-wise derivation: `derives Clone(T), Copy(T)`,
  `derives Clone()` for none (RFC-0227, `metel-core#2067`). It replaces the `via` clause, which is a parse error naming
  the new form. A `pub` generic type states its flow for `Clone` as well as `Copy`; std's `Option` and `Result` are
  `derives Clone(T), Copy(T)`.
- Aspect declaration properties (RFC-0212): `declared`, `derivable`, `implicit` (std only) and `auto` (reserved),
  written before `aspect`. T0045 is a misused property.
- Super-aspects (RFC-0213, RFC-0235): `aspect Ord requires Eq`, exclusions `aspect Copy requires !Drop`, and the mark
  `derived` on a std super. A bound proves its supers; an impl needs a coherent impl of each; T0044 is an invalid
  super-aspect list. `Copy` and `Drop` can no longer be granted to one type (T0015, was T0001).
- **Breaking:** super-aspects follow `requires`, and the mark is `derived` (RFC-0235, `metel-core#2068`). The colon
  after an aspect's name and the mark `deriving` are parse errors naming the new spelling; `requires` and `derived`
  are reserved words.
- `Clone` is derivable: `derives Clone` clones each field in declaration order (enum payloads by
  variant, anonymous records by label). `Copy` requires a derived `Clone` (RFC-0234, `metel-core#2066`): `derives Copy`
  without `Clone` is T0046, `copy struct` declares both, and `T: Copy` proves `T: Clone`. Nothing is generated from
  the `Copy` entry any more, so each aspect has its own flow and `W<String>` can be `Clone` where it is not `Copy`. Built-in kinds: the unit type, tuples of `Clone` parts, `Copy` closures and shared references are
  `Clone`; `Option`, `Result` and `List` are `Clone` in std (`metel-core#270`).
- The unit type is `Copy` under `--move-check` as in a bound (`metel-core#1784`). `[e; N]` with `N > 1` needs a `Copy`
  element (T0012).
- `--move-check` no longer fails with the internal error I0011 when a generic body's ownership is undecided: it is
  T0047, naming the type (`metel-core#1814`).

- Aspects on a residual (RFC-0211, `metel-core#1830`): a residual of a nominal brand is `Copy` only when the brand's declaration
  grants `Copy` and every present field is `Copy`. A written or derived impl of the whole type does not apply to it. Every other
  bound or method call that fails on a residual is T0012, with a note naming the cause.
- Computed flows (RFC-0224, `metel-core#1818`, `#1819`, `#1938`, `#1941`, `#1964`): the `Copy` flow of a declaration with no argument
  list is computed exactly. A flow argument is `Copy` by the rule of its own type form, a derived `Clone` gets its own exact flow,
  and declarations in function bodies are solved with the other declarations of their block. A `Copy` grant written in a block
  body is honoured for the block-local type (`metel-core#1908`). A `pub` generic type must state a non-empty flow
  (`metel-core#1820`). `Option<i64>` is copied and `Option<String>` still moves (`metel-core#1752`, `#2009`).
- A use-after-move of a non-`Copy` nominal says why it is not `Copy`: that `Wrapper<T>` is `Copy` only when `T` is and `T` has no
  `Copy` bound, or that the argument is itself not `Copy` (`metel-core#1959`). When the stored facts cannot name the reason, the
  message says it is a checker limitation and not a finding about the program.
- `x.clone()` with `x: &&U` clones the `&U` it points at, since a shared reference is `Clone` for every referent (`metel-core#1929`).
- A record spread does not move the field it replaces under `--move-check`, including through an abstract row (RFC-0191,
  `metel-core#1887`).

**Fixes:**

- A struct or fieldful-variant literal written with a module prefix resolves without a glob import: after
  `import lib::double;`, `lib::Counter { n = 2 }` and `lib::Kind::B { n = 1 }` construct the types their prefix
  names, as a unit variant or a static method does. The type must be `pub` unless the prefix names the current
  module (`metel-core#1772`).
- A record pattern over a named record in a generic function is analysed by `--move-check` instead of failing with
  the internal error I0011 (`metel-core#2056`).
- An explicit `derives Copy(T)` or `derives Clone(T)` beside the `copy` keyword replaces the keyword's own entry, so
  its flow counts; it used to be dropped, which made `H<String>` copyable in `copy struct H<T> derives Copy(T)`
  (`metel-core#2070`).

- A bound that names an aspect type argument (`X: Conv<i64>`) was satisfied by an impl with a different argument, so a `String`
  came back typed as `i64`. It is now T0012, naming what the type implements, for a local function and for one imported from another
  module (`metel-core#1984`, `#1988`). A negative impl overrides a blanket positive one (`metel-core#1985`).
- A call through a bound runs the impl for the bound's aspect type arguments, and a call through two bounds of one aspect that both
  provide the method is T0013, where it was a misleading T0001 (`metel-core#1987`).
- A bare-parameter blanket impl (`extend<T> T: Marker`) overlaps an explicit impl of the same aspect and is T0015, with or without
  aspect type arguments (`metel-core#1992`). Impls written in a block body are checked for coherence, orphan and negative-impl rules
  like module-level ones, where they were never checked (`metel-core#1993`, `#1997`).
- Block-local types and impls: an impl records its aspect type arguments, associated types and negative impls, hand-written methods
  are recorded and run, an impl of a type declared in a generic function's body is built once and analysed, and a generic body that
  declares local types is analysed with their impls (`metel-core#1969`, `#1970`, `#1973`, `#1974`, `#1979`).
- `--move-check` keeps a closure's ownership contract in a generic body when the closure is held in an array, a shared type argument or
  a nested aggregate, passed through a generic call or returned through a generic method, and a function item joins the contracts
  (`metel-core#1960`, `#1982`, `#2000`, `#2010`, `#2011`, `#2012`, `#2013`, `#2014`). A method of an impl of an aspect with type
  arguments is analysed (`metel-core#1994`), record sub-patterns are retained in generic bodies (`metel-core#2035`), and a closure
  call result in a generic body and a `Copy` struct with a literal type argument no longer give false errors (`metel-core#2085`,
  `#2079`).
- In a generic body the `Copy` of a record that takes no type arguments is decided as a concrete body decides it, which removes a
  false T0019 (`metel-core#2009`). A generic impl's associated function is callable through its type path
  (`metel-core#1888`).

**Development note:** RFC-0100's constructor-call experiment is withdrawn (`metel-core#1945`): structs,
  named records and fieldful enum variants again use nominal braces such as
  `Point { x = 1, y = 2 }`, with shorthand fields permitted. Ordinary function
  keyword arguments remain supported. RFC-0100 is back under review; explicit
  and inferred construction are proposed separately in RFC-0226.

**Known limits:** `.[expr]` label variables are not part of v0.16.0; the minting form and
`Construct` belong to RFC-0114 and are not implemented.

**Feature-interaction coverage:**

<!-- feature-matrix:start -->
**Feature-interaction coverage for v0.16.0** (24 new features, a registry of 101). A pair has evidence when a fixture cites a rule of each feature.

*New features against each other*

| Tier | Pairs | With evidence | Covered | Partial | Open | Mean rule coverage |
|---|---:|---:|---:|---:|---:|---:|
| A (same subsystem) | 84 | 84 (100%) | 1 | 83 | 0 | 46.9% |
| B (adjacent) | 49 | 49 (100%) | 0 | 49 | 0 | 34.0% |
| C (other) | 143 | 76 (53%) | 4 | 72 | 67 | 23.1% |
| **All** | 276 | 209 (76%) | 5 | 204 | 67 | 32.3% |

*New features against older ones*

| Tier | Pairs | With evidence | Covered | Partial | Open | Mean rule coverage |
|---|---:|---:|---:|---:|---:|---:|
| A (same subsystem) | 181 | 99 (55%) | 4 | 95 | 82 | 20.4% |
| B (adjacent) | 299 | 47 (16%) | 1 | 46 | 252 | 5.5% |
| C (other) | 1368 | 161 (12%) | 1 | 160 | 1207 | 3.7% |
| **All** | 1848 | 307 (17%) | 6 | 301 | 1541 | 5.6% |

Rules owned by the new features: 147, cited by at least one fixture: 145 (99%).
Release gate: **PASS**. Open Tier A cells: 0, partial: 178, bulk-deferred: 82. No gate violations.
<!-- feature-matrix:end -->

## v0.15.0

**Released 2026-11-02.** The first language-visible release after v0.14.1. It makes named declarations write
their signature, gives a `let`-bound closure one type, stops a local `fun` from seeing its enclosing function's
locals, renames `Perhaps` to `Option` with `?` working on it, removes the implicit read through a reference,
replaces the `row` kind with `record`, and fixes the language-visible defects found along the way. It also widens
what `--move-check` can analyse in a generic body.

**Breaking changes:**

- An unannotated `let`-bound closure has one type (RFC-0196, `metel-core#1718`). Inference no longer
  invents type parameters for it: `let id := |x| { x }; id(1); id(true);` is `T0001`, "`id` has one type, fixed by
  its first use", and the polymorphic helper is a generic `fun id<T>(x: T) -> T { x }`. Two forms stay
  polymorphic because the polymorphism is declared: `let f := identity;` for a generic function (RFC-0138), and
  a closure with a written open-record parameter (`|p: { x: i64, .. }| p.x`). A closure bound by a top-level
  `let` must be determined by its own initializer (`T0002`), so its type no longer depends on which function is
  checked first. Inside a generic function the parameters of a `let`-bound closure are written (`T0002` at the
  definition, where the first call used to report `I0010`; `metel-core#1704`). A closure over a `Copy` value such
  as `|x| (x, x)` now passes `--move-check`, and the `#1691` move-check gap no longer exists. In the repository,
  16 fixtures that used a closure at several types were rewritten; no documentation example needed a change.
- A `fun` declared inside a function body no longer sees the enclosing function's locals or type
  parameters (RFC-0195, `metel-core#1714`). Naming a parameter, a `let` or `var`, `self` or a closure's
  capture from a local `fun` is `T0003`, with the closure rewrite and "pass it as a parameter" as the fixes;
  using the enclosing function's type parameter says to declare `<T>` on the local function. The generic and
  non-generic forms now agree (the generic one was an internal error, `I0010`). Sibling local functions, local
  types and module-level bindings are still visible, and local functions are still hoisted. A body that
  captures state is a closure: `let bump := [&var n] var || { n += 1; };`. A nested function can no longer
  reach the enclosing function's type parameters, as before, with a clearer message.
- A named function, method or local function writes its signature (RFC-0193, `metel-core#1713`). A parameter
  with no type is `T0010`, as it already was on a `public` function: "parameter `x` of `identity` has no type;
  write `x: <Type>`, or, if it is used at several types, make `identity` generic". An omitted return type means
  `()` at every declaration kind (a private free function used to infer it from its body), so a non-unit body is
  `T0001`: "`triple` has no return type, so it returns `()`, but its body evaluates to `i64`", with `-> i64` as the
  help and, for a private function with typed parameters that needs no generics, calls nothing recursively and is
  only used after its declaration, the equivalent closure (`let triple := |x: i64| { x * 3 };`). Closures are
  unchanged and still infer their parameter and return types. `public let` and `public var` are rejected with a
  message that names the fix (write a `public fun`). The `T0032` advice no longer suggests omitting a return
  type. The standard library needed no change; in the repository, 24 fixtures and two documentation examples
  were rewritten.
- The `row` generic-parameter kind and the field-wise constraint keyword `all` are removed
  (RFC-0186, `metel-core#1644`, `metel-core#1653`). A parameter that stands for a record, or for the
  rest of one, is declared `record R`; `..R` is still how its row is written (a record tail, a row
  argument such as `Packet<..R>`, a residual projection). A bound over every field is
  `where ..R: Aspect`, and for packs `..Ts: Aspect`. Rewrite `<row R>` as `<record R>` and
  `where all R: A` as `where ..R: A`; nothing else changes. `row` is no longer a reserved word.
  The old spellings are errors that name the replacement: "the `row` kind was removed; declare
  `record R`" and "`all` was removed; write `where ..R: A`". The interim `each` spelling never
  shipped and is rejected with the same hint. `R` and `{ ..R }` are both valid in a generic body.
  The specification, tutorials, and checked code in dated posts are updated.
- A branded record's row view `{ ..R }` is anonymous, so methods and aspect implementations
  belonging to its brand do not carry over. Converting an owned branded record to its row
  transfers the fields and is rejected for types implementing `Drop`; borrowed open-row views
  leave the original value intact (`metel-core#1650`).
- `Perhaps<T>` is renamed `Option<T>` (RFC-0184, `metel-core#1625`). Only the name changes: the variants
  `Some { value }` and `None`, every method (`is_some`, `unwrap_or`, `and_then`, `ok_or`, `yolo`, ...),
  and all type-checking behaviour are as before. Write `Option<T>` in annotations, `Option::None` and
  `std::core::Option::Some { .. }` in paths, and `import std::core::Option`. There is no alias:
  `Perhaps` is no longer a name in `std::core`, and using it where nothing declares it is `T0003` with
  the message "`Perhaps` is now `Option`" (for a type, a path, an expression or pattern name, and an
  import). A module that declares its own `Perhaps` is unaffected, and `Option` may be shadowed by a
  module or block declaration like `Result` and `List`. Diagnostics that print the type now print
  `Option<String>`. The specification, tutorials and getting-started pages say `Option`; dated posts
  are left as published.
- A reference is no longer read out implicitly as its referent (RFC-0185, `metel-core#1631`).
  Reading the value a reference points to is always `*r`; one `*` per layer of a chain. These now
  fail with `T0001`, "expected `i64`, found `&i64`", and the help line "read the value out with
  `*r` (copies a Copy referent)": `let y: i64 := r;`, a call argument `take(r)`, `return r`, a
  tail expression, `break r`, and an ascription `(r: i64)`. Write `let y: i64 := *r;`,
  `take(*r)`, `return *r`, `*r` as the tail, `break *r`, and `(*r: i64)`; use `**rr` for
  `rr: &&i64`. Field access, indexing and method calls still auto-dereference, `&var T` still
  coerces to `&T`, and ascription still performs `dyn` and `[T; N]` to `[T]` coercions. Error code
  `T0024` (read-copy of a non-`Copy` value) is retired: a non-`Copy` read is `T0001` when
  implicit and `T0019` under `--move-check` when written `*r`. The specification and tutorials
  are updated.
- A closure with no capture list that writes an implicitly captured `Copy` binding now needs
  `var`, as one with a capture list always did (`metel-core#1641`, `spec.functions.closures.legality-25`).
  Assigning to it (including a field or index of it) or taking `&var` of it was accepted before;
  the closure mutated a private copy and the outer binding stayed unchanged. It is now `T0028`
  naming the capture and the fixes: write `var` (the closure keeps mutating its own copy across
  calls), stop mutating, or share the binding with `[&var x]`. `&var x` on a listed by-value
  capture is rejected the same way. Calling a `&var self` method on a capture
  is a write to it too, so `[s] || { s.inc(); }` and `|| { s.inc(); }` need `var` (`metel-core#1676`);
  that includes a receiver whose type is a generic parameter (`metel-core#1684`). The check is made
  where a generic function is written, so a generic function that is never called is rejected too,
  and the first call no longer reports an internal error. It applies to a closure bound with `let`
  or `var` and no annotation; a closure passed where a function type is expected is still judged
  against that type.
- An unsuffixed integer literal must fit the integer type it takes from its context (`metel-core#1482`).
  `let a: u8 := 300;` printed `44` and `let a: u8 := -1;` kept `-1`; both are now `P0002`, "integer literal
  `300` does not fit `u8` (0..=255)", at the literal. The check reaches a literal through an annotation, a
  parameter, a return type, a struct field, an array element and a sibling operand (`x + 300` with
  `x: u8`). A negative literal is judged as the value it writes, so `-128` fits `i8` and `-129` does not.
  A cast still wraps on purpose (`300 as u8` is `44`). `P0002` was already the code for a literal outside
  `i64` and for a suffixed literal outside its width. No fixture, documentation example or standard-library
  source relied on a literal wrapping.
- A closure that moves a non-`Copy` capture out of its environment needs `once` however it does so
  (`metel-core#1721`, `spec.functions.closures.legality-8`). Only returning the capture as the closure's
  tail was `T0027` before. Binding it (`let t := s;`), passing it by value to a call or method call,
  assigning it, returning it with `return` or `break`, or storing it in a tuple, array, record or struct
  literal was accepted, so `[s] || { take(s); }` could be called twice on an environment it had already
  moved out of. All of these are now `T0027`, in a generic function at the place it is written. A closure
  passed to a parameter that is not `once` is judged against that parameter; one fixture passed a consuming
  closure to a plain parameter and now declares the parameter `once`.

**Language:**

- A closure may borrow a local that shadows an enclosing closure's by-value capture.
  The interim T0030 restriction still applies when the borrow names the captured binding
  itself (`metel-core#1613`).
- A closure parameter may be written without a type (`|x| { x * 2 }`), as RFC-0154 always said.
  It takes its type from the expected function type (an argument, an annotated `let`, a struct
  field) or from the body; `T0002` remains for a parameter nothing determines, with a message that
  says what would (`metel-core#1624`).
- Explicit type arguments on a function with an open-record (row) parameter are now a clear error instead of a
  miscount or a mis-bound argument: `get_x::<{ name: i64 }>(…)` was "expected 2 type argument(s), got 1", and a
  second argument bound to the wrong variable. The message says to remove the `::<…>`; the row is inferred from
  the arguments. Pinning a row parameter is a known gap (`GAP-FUNCTIONS-005`, `metel-core#1647`). Functions
  without a row parameter pin their generics in declaration order, unchanged (`metel-core#1646`).
- `?` now works on `Option<T>` (RFC-0182, `metel-core#1635`). In a function or closure that returns
  `Option<U>`, `e?` with `e: Option<T>` is the `Some` value, or returns `None`. The operand's
  type constructor must match the enclosing return type's; mixed use stays an error
  (`T0001`) whose help line names the bridge, `.ok_or(...)` or `.ok()`, and the message no
  longer shows inference variables. `?` recognises the core `Result`/`Option` by declaration
  identity, so a module that declares its own `Result` or `Option` no longer breaks `?` on
  standard-library values.
- A `struct`, `record` or `enum` declared in a block now shadows a type of the same name from an
  outer scope: a module-level type, an imported one, or a `std::core` type, as the scoping rules
  and `modules.md` always said. The innermost declaration wins inside its block and the outer type
  is back in scope after it. Before, the declaration was accepted but later uses of the name
  resolved to the outer type, so `struct P { y: i64 }` in a function body next to a module-level
  `struct P { x: i64 }` failed with "no field `y` on `P`" (`metel-core#1615`).
- A module-qualified variant literal names the enum its prefix names, even when the current module
  declares an enum of the same name: `std::core::Option::Some { value = 1 }` builds the core
  `Option` where the module has its own `enum Option { .. }`. Before, the literal resolved to the
  module's enum by its bare name and failed with "no variant `Some` on enum `Option`". A type
  parameter the literal does not determine (the `E` of `Result::Ok { value = 1 }`) still needs an
  annotation, as without shadowing (`metel-core#1616`).
- A module-qualified path to a unit variant is a value: `lib::Kind::A`, or `std::core::Option::None`
  by its full path. It was `undefined name` in an expression, and the type-qualified `Kind::A` it
  stands for needs `Kind` in scope and names the module's own enum when it declares one. The path
  now names the enum its module prefix names, so the core `None` can be written even where a module
  declares its own `Option`. A path to a fieldful or unknown variant is still an unresolved name,
  and a qualified variant in a pattern is not part of the grammar (`metel-core#1680`).
- A module-qualified path to a static method is a value or a call: `lib::Counter::new()`,
  `lib::Counter::with(5)`, `std::core::List::new()`, or the method as a value
  (`let make := lib::Counter::with;`). It was `undefined name` in an expression. The path names the
  type its module prefix names, so it works without importing the type and where the module declares
  its own type of that name; `std::core::List::new()` is the core `List` even beside a local
  `struct List`. A path naming no member of the type is still an unresolved name, reported as written
  (`metel-core#1683`).
- A closure bound with `let` inside a generic function may return, or be built from, a value whose
  type is the function's own type parameter: `let f := || { x }; f()` with `x: T`. The first call of
  the function used to report an internal error (`I0010`), because the closure was treated as
  polymorphic in `T`, which belongs to the enclosing function. A closure that does not depend on the
  surrounding code is still polymorphic (`metel-core#1688`).
- Two more closure diagnostics are made where a generic function is written, so it is rejected even
  if it is never called, instead of reporting an internal error (`I0010`) at its first call:
  returning a by-value capture of a generic type that is not `Copy` from a closure not written
  `once` (`T0027`, `closure consumes captured x; write once`), and calling a `var` closure through a
  shared reference, whether the callee is a `&` to one or a field, element or index of a `&` binding
  (`T0029`). Both apply to a closure bound with `let` or `var` and no annotation for `T0027`, and to
  any call for `T0029`. A closure passed as an argument to a function or to a method on a struct
  or enum is judged the same way, against its parameter: a `once` or `var` parameter supplies the
  qualifier, a plain one does not, and a generic parameter leaves the closure as written
  (`metel-core#1684`).
- A closure passed to a method of a struct or enum takes its `once` and `var` from the parameter it is
  passed to, as it does for a function call (`metel-core#1699`). The method's whole function type was
  unified with the closure's, so an unqualified closure had to match the parameter's written qualifier
  exactly; the receiver, each argument and the result are now related separately. A mutating closure passed
  to a reading parameter is still `T0028`.
- A generic struct imported from another module can be built with different types for different
  parameters: `Pair { first = 5, second = "hello" }` for an imported `Pair<A, B>` was "cannot unify an
  integer literal with String" (`metel-core#1715`). The importing module's fresh type variables could
  collide with the struct's declared ones and collapse two parameters into one; they no longer can.
- An integer literal and a float literal that end up with one type are a type error where they meet:
  `let k := 10; k + 1.5` is `T0001`, "cannot apply `+` to an integer literal and a float literal". It type-checked
  and failed at run time with an internal error. Separate literal bindings still default independently
  (`metel-core#1719`).
- The check that rejects calling a `var` closure through a shared reference (`T0029`) looks at every step of
  the callee, not only its root: a field or tuple element that holds a `&` in the middle of the chain
  (`(h.cell.go)()` with `h.cell: &Cell`) is rejected, and an exclusive `&var` step is accepted
  (`metel-core#1703`).
- Assigning to something that is not a place is a syntax error, not an internal error. `(a, b) := (b, a)`,
  `f() := 2`, and a field, tuple element or index of a call result or a literal (`make().f := 1`,
  `[1, 2][0] := 3`) are `P0001`, which names the supported targets: a name, a field, a tuple element, an
  index or a dereference. There is no destructuring assignment (`metel-core#1591`, `metel-core#1740`). The
  specification now states the assignment targets and the order of evaluation, the right-hand side first
  (`spec.expressions.assignment`).
- A bare reference to an overloaded function says it is overloaded (`T0003`) instead of "undefined name":
  `let g := f;` and `apply(f)` where `f` has several definitions. Whether a function value should select a
  definition from its expected type is not decided (`metel-core#1230`, `GAP-FUNCTIONS-001`).
- `root::name` in the root module, and `root::` or `super::` paths to an item of a module that does not depend
  on the current one, resolve to the item they name; `root::util::g()` works without importing `util` where
  another import reaches it. A path that names an item of a module that imports the current one is a circular
  module dependency (`P0001`), reported at the path as an import cycle is, where it used to be "undefined
  name" (`metel-core#1221`).
- A `dyn` type written with an aspect imported under an alias names the declared aspect: with
  `import shapes::Shape as Sh;`, `&dyn Sh` finds `Shape`'s methods (`metel-core#1223`).
- A `record` after a field was moved out can be spread. `{ ..b }` and `{ extra = 1, ..b }` after
  `let a := b.value;` build an anonymous record of the remaining fields, as spreading the whole record does.
  A written label that collides reports the field ("record spread already contains field") instead of "cannot
  prove field absent" (`metel-core#1459`).
- A bound forwarded through a nominal's row argument is rejected where the function is written. Passing
  `r: Req<..R>` to a function that requires `where ..R: Copy`, without declaring the bound, is `T0012` at the
  definition; it used to be accepted and to fail with `I0010` at the first call. The same holds for
  `Req<..{ id: i64, ..R }>`. The field-wise bound is printed `every field: Copy`, not the removed
  `all: Copy` (`metel-core#1495`).
- `--move-check` analyses more generic bodies instead of reporting `I0011`: a body that dereferences a call
  result (`metel-core#1632`), passes a widened function value (`metel-core#1690`), builds a `many` closure
  that owns a capture (`metel-core#1693`) or borrows a closure (`metel-core#1696`), declares nested
  functions, which are analysed as definitions of their own, or declares block-local structs and enums
  (`metel-core#1732`, ADR-0068). An assignment's right-hand side is checked before its target, as it runs, so
  `a[slot(&s)] := take(s);` is a use of a moved value (`metel-core#1431`).
- A literal takes the type inference gave it wherever it is stored, not only where its position names the type.
  `s.g := 7` for a `u8` field, `a[0] := 9` for a `[u8; 2]`, a literal in an enum variant field
  (`Option::Some { value = 255 }` for `Option<u8>`), a tuple element, a nested array element and an `f32`
  field were stored as an `i64` or `f64`, so the next operation on the value was an internal error
  (`metel-core#1761`).
- A closure with a capture list may call a function declared in the enclosing block. The function is an
  item, not a captured value, so it needs no entry in the list; `T0026` named it as unlisted, and a call
  through it failed at run time, including inside a generic function and through a nested closure
  (`metel-core#1762`).
- `root::`, `self::` and `super::` work before a type name in a qualified path: `root::Counter::new()`,
  `root::Counter::new` as a value, `root::Counter { n = 1 }`, `root::Kind::A` and `super::shared::Kind::B { .. }`.
  They were `T0003`. A type path into a module that imports the current one is the circular-dependency error
  `P0001`, as a `root::` path to a function already was (`metel-core#1763`).
- A local binding shadows an outer generic function of the same name when a call is typed. With
  `fun f<T>(x: T) -> T` at module level and `let f := |x: i64| -> i64 { x + 1 };` in a body, `f("a")` was
  checked against the outer generic and failed at run time with an internal error; it is now `T0001`, "`f` has
  one type" (`metel-core#1766`).
- `--move-check` analyses `?` on `Option` and on `Result` in a generic body (the failure is built from the
  bound error; a `Result` whose error type needs a `From` conversion is still `I0011`, `metel-core#1770`), a
  module-qualified static method such as `lib::Counter::with(1)`, a `Copy` field read out of a temporary
  (`make().inner.n`), and a call to a polymorphic local callee: a nested generic function or a closure with an
  open-record parameter (`metel-core#1764`, `#1767`, `#1766`, `#1749`).
- Two diagnostics say why. An aspect impl method that omits its return type, against an aspect that declares one,
  is `T0012` saying the method returns `()` because it has no return type and the aspect declares one; it does not
  take the aspect's (`metel-core#1756`). A `public` function whose body is a record literal and which has no
  return type gets a `T0010` that points to writing the fields in full or naming a `record` or a type alias
  (`metel-core#1666`).

## v0.14.1

**Released 2026-10-26.** A patch release of diagnostics, block-local types, name resolution and
tooling. It is the first patch to carry language-visible fixes; the milestone records each one as an
exception to "no accepted programs change" (the rejected-to-accepted list, the accepted-to-rejected
list `T0037`, `T0038`, `T0034`, and the `--move-check`-only identity fixes). No syntax changes.

**Diagnostics:**

- A method call on a function value (`f.clone()`, or `"${f}"`, which calls `to_string`) is
  now `T0003`, "no method `clone` on `|i64| -> i64`: a function type implements no aspect, so it
  has no methods". It was `T0002`, "cannot infer receiver type for method call; add a type
  annotation", which sent the user to an annotation the receiver already had
  (`metel-core#1242`).
- Passing a whole struct where a narrowed type is required (`take(s)` for a parameter
  `Strings.{ a, c }`, or `let t: Strings.{ a, c } := s`) no longer says "a partially-moved
  `Strings` cannot be used where the whole `Strings` is required", which names the opposite
  situation: nothing was moved. It now says the value is whole, that the position requires the
  narrowed type, and that narrowing happens through an explicit move or projection
  (`value.{ a, c }`), not at a call or binding. The program was already rejected; only the
  wording changes (`metel-core#1458`).
- A record that does not fit a structurally written record type (`{ x: i64, y: i64 }`; an argument,
  an annotated `let`, a field initializer) now reports the difference as a record diff instead of the
  raw types: ``the record
  is missing field `y` (expected `{ x: i64, y: i64 }`, found `{ x: integer }`)``, ``field `z` is not
  part of `{ x: i64, y: i64 }` ``, or ``field `x`: expected `i64`, found `String` ``. Before, it was
  `cannot unify { x: ?1 } with { x: i64, y: i64 }`, with an internal inference variable and no
  hint which field was wrong. The code stays `T0001`; the same mismatch through a row bound is
  `T0012` in the same words (`metel-core#1483`). A record checked against a *named* `record` still
  prints the raw types, with an inference variable (`cannot unify { x: ?1 } with P`); that is
  `metel-core#1618`.
- `T0032` for an anonymous open record (`{ x: T, .. }`) in a return type no longer advises naming a
  row parameter alone, which a function with no row input cannot do. It lists what works in that
  position. A private function: omit the return type so the exact record is inferred, write the
  record in full, or name a row parameter when the row comes from an argument. A method or an
  aspect method declaration: write the record in full or name a row parameter (leaving the type
  out makes it return `()`). A closure: omit the annotation or write the record in full. In a
  written function type it says to share one `R` between the parameter and the result
  (`metel-core#1484`).

**Move checking fixes:**

- `--move-check` judged a block-local record by the wrong type when an earlier record in the same
  module had the same name and the same field names but different field types (`record P { x: i64 }`
  in one function, `record P { x: String }` in another). The later one took the earlier one's
  `Copy`-ness, so a use-after-move of the non-`Copy` record was accepted, and a valid copy of the
  `Copy` record was rejected as "use of moved value". Each record is now judged by its own fields
  (`metel-core#1553`).
- The same confusion remained for block-local types with no fields. A record with no fields is `Copy`
  and a struct with none is not, but a same-named one declared later was still judged by the first:
  with `--move-check`, a use-after-move of a zero-field struct that followed a zero-field record was
  accepted, and a valid copy of a zero-field record that followed a zero-field struct was rejected.
  A block-local struct or record is now identified by its own declaration, not by its name and
  field names (`metel-core#1555`).
- A unit or struct-like variant of an enum declared inside a function body could not be used:
  `Mode::A` reported an internal error (`I0001`) and `M::A { x = 1 }` reported `unknown enum`
  (`T0003`), although the declaration itself type-checked. Block-local enums can now be
  constructed and matched, and a `match` on one is checked for exhaustiveness against its own
  variants (`metel-core#1557`).
- A struct, record or enum declared inside a function body could not be named once an inner block had
  declared a type with the same name: `struct P { x: i64 }` followed by an `if (true) { struct P { y: i64 } }`
  made the later `P { x = 2 }` fail with `unknown struct`. The outer type is now back in scope when the
  inner block ends, at any nesting depth (`metel-core#1561`).
- A `struct`, `record` or `enum` declared inside a function body can now have type parameters.
  The declaration was accepted before but the parameter was dropped, so every use failed with an
  unrelated `cannot unify ... 'T'`. `record Box<T> { x: T }` in a function body now behaves like the
  same declaration at top level: `Box { x = 1 }`, `Box<i64>` annotations, field reads, bounds
  (`T0012`) and `--move-check` Copy-ness all work (`metel-core#1556`). A phantom parameter
  (`record Marker<T> {}`) still needs an annotation, as at top level.
- A struct pattern naming a `struct` or `record` declared inside a function body
  (`match (p) { Point { x, .. } => ... }`) was an internal error (`I0001: invalid pattern path`).
  It now binds the fields, for generic local types at the scrutinee's type arguments, and an
  unknown field is `T0003` as for a top-level struct (`metel-core#1565`).
- Inside a block that declares an enum with the same name as an outer one, a `match` on a value of
  the outer enum resolved its bare-variant patterns against the inner enum and silently took no arm.
  Block-local types now keep their identity on annotations and on enum values, so the value is matched
  against its own enum (`metel-core#1568`).
- A top-level name declared twice in one namespace of a module is now an error (`T0037`). Before,
  `struct Foo` twice, a `struct` and an `enum` (or `aspect`, or `type` alias) of one name, and a `let`
  beside a `fun` of one name were all accepted, and the second declaration silently shared the first
  one's identity. Types and values are separate namespaces, so `struct Foo` and `fun Foo` still
  coexist, and functions of one name remain an overload set (`metel-core#1560`).
- A struct and a function of one name now have separate identities. Before, they shared one internal
  id, so only the first kept its definition location (go-to-definition could not find the second), and
  every consumer of the id had to happen to be per-kind. Imports bring a name in every namespace the
  source module provides it in; a name public in either namespace is importable, and a private function
  no longer blocks the import of a public type of its name (`metel-core#1571`).
- Using a private function whose name an imported public type shares (`import lib::Foo;` then `Foo()`,
  with `public struct Foo` and a private `fun Foo` in `lib`) was reported as `undefined name`. It is now
  the visibility error `T0009`, as it already was for a private function on its own. The import itself
  is accepted because the type is public, so the error is reported at the use, and a local of the same
  name still shadows it (`metel-core#1575`).
- A local `let`, `var` or parameter did not shadow a function of the same name declared in the same
  module when the name was used as a value: `fun f() ...` and `let f := 9; f == 9` compared an integer
  with the function and failed with a type error. The innermost binding now wins whichever kind it is,
  and the function is back once the local's scope ends (`metel-core#1578`).
- Declaring a type with the name of an intrinsic type (`struct String`, `enum Char`, `type boolean := ...`,
  a block-local `struct u8`, ...) was accepted, and the program then behaved inconsistently: some uses of
  the name meant the primitive and some the new type, and `println` of an ordinary string failed with
  `String does not implement Display`. The fifteen intrinsic type names are now reserved in the type
  namespace and declaring one is the error `T0038`. A function or `let` may still use the name, and the
  types `std::core` declares (`List`, `Perhaps`, ...) are not affected (`metel-core#1582`).
- A module that declared its own `Perhaps` or `Result` broke every use of the core one on values from
  std: `match (std::env::get("X")) { Some { value } => ... }` failed with `T0003` "unresolved pattern
  path `Some`", and `.ok_or(...)` on such a value with `I0001` "no method `ok_or` on `Perhaps`". Patterns
  and method calls on a value now use the type the value actually has, so shadowing a core type behaves
  the same as shadowing any other (`metel-core#1585`).
- A qualified path to a `std::core` type in a type position (`std::core::Perhaps<i64>`) was rejected
  as `unknown type`, although the same path already worked in an expression where nothing shadows the
  name. It now resolves, so the core type can be named in a type position when a module shadows its
  name. In an expression, `std::core::Result::Ok { .. }` still resolves to the module's own `Result`
  when it declares one (`metel-core#1587`, `metel-core#1616`).
- A variant of an aliased core enum could not be built against an annotation that uses the alias:
  `import std::core::Result as CR;` with `let r: CR<i64, String> := CR::Ok { value = 1 }` failed with
  `T0002`, because the type parameter the variant does not fix (`E`) was not taken from the
  annotation. It is now (`metel-core#1588`).
- A method defined twice in one aspect impl (`extend S: Tag { fun t ... fun t ... }`), or declared
  twice in one `aspect`, was accepted and the later definition silently won. It is now `T0034`,
  as it already was for inherent `extend` blocks (`metel-core#1229`).

**Known issues (tracked, none new in this release):**

- A `struct`, `record` or `enum` declared inside a function does not shadow a same-named module-level,
  imported or `std::core` type; the outer type is still the one the name resolves to
  (`metel-core#1615`).
- `std::core::Result::Ok { .. }` in an expression names the module's own `Result` when the module
  declares one (`metel-core#1616`).
- A record checked against a named `record` reports `cannot unify { x: ?1 } with P`
  (`metel-core#1618`).
- `T0030` rejects a `[&x]` borrow of a local that shadows an enclosing closure's by-value capture of
  the same name (`metel-core#1613`).

## v0.14.0

**Released 2026-10-18.** This release adds named records and reusable open rows, checks
generic bodies against their declared bounds, and switches array types to prefix notation.

**Named records and open rows (RFC-0120, RFC-0121):**

- Fields of a named record are public by construction and are written without a
  visibility modifier: `record Point { x: f64, y: f64 }`. A `public` written on a record
  field is a syntax error (`P0001`) that explains the rule (`metel-core#1440`).
- Named records retain nominal identity while participating in structural record
  operations. Block-local record declarations also retain their own identities
  (`metel-core#1307`).
- Open record types can carry a reusable row tail, including in nominal record
  fields and generic type arguments. Row parameters are supported in functions,
  methods, native function signatures, and nominal types; row extension supports
  both head-first and tail-first notation.
- Row equations such as `where R = { token: String, ..Rest }` derive a remainder
  at calls and preserve its typed facts inside generic bodies. Residual types and
  conditional implementations account for remaining fields after partial moves.
- A by-value open-row parameter takes the whole record: the fields it does not name
  are the callee's to move, return or drop and need not be `Copy`, and the inline
  `{ f: T, ..Rest }` spelling now agrees with the row-equation form (RFC-0179,
  `metel-core#1469`, `#1471`). Passing a `Drop` type to such a parameter is `T0036` until drop
  dispatch against a narrowed residual exists (`#949`). `T0033` now covers only spreading a
  record through a reference.
- A row argument can be a literal row, so a setter that adds a field can write its
  return type: `Request<..{ host: String, ..R }>`, with closed forms `..{ host: String }`
  and `..{}` (RFC-0180, `metel-core#1473`).
- A private field stays private through a residual, and a public signature may not
  name one (`T0009`, `metel-core#1488`).
- Equation-derived remainders grant conditional methods requiring excluded
  labels, row-parameter aliases substitute their tails, and renamed imported
  row nominals preserve their type arguments (`metel-core#1423`, `#1425`, `#1426`).
- Imported public nominal aliases retain their definition-site identities through
  renames and re-exports. Importing an alias does not bring its underlying bare
  constructor into scope (`metel-core#1414`).
- An open record with an anonymous tail, `{ x: i64, .. }`, is accepted in `let`/`var`
  annotations and closure parameters (a closure generalises over the tail, and the
  annotation's field types apply to the initializer). In a return type or a written
  function type it is `T0032`, as is a fixed-field open record in a struct or record field,
  which used to panic (RFC-0181, `metel-core#1478`, `#1324`).
- A projection `h.{ f }` moves a non-`Copy` field and keeps the brand. Using the moved-out
  field again, by read or by projecting it again, is `T0019` with or without `--move-check`;
  borrowing a projection of a non-`Copy` field is `T0001` (`metel-core#1454`, `#1455`).
- A field can be written through `&var` to a residual at its present fields; an absent field
  is `T0003` (`metel-core#1465`). A typed negative row bound such as `!{ token: String }`
  does not prove a spread label absent (`metel-core#1456`). `Handle.{ ..R }` and
  `Handle.{ fd, ..R }` are function-parameter forms and report a targeted error elsewhere
  (`metel-core#1460`, `#1461`).
- Chained row-extending functions over a nominal wrapper keep the fields added earlier
  (`metel-core#1472`).
- `extend<record T: { x, .. }> T: Aspect` is rejected at the declaration with `T0001`, pointing
  to the row-target spelling that applies; it used to be accepted and never apply
  (`metel-core#1241`).

**Field-wise row bounds (RFC-0123, `metel-core#1302`):**

- `where all R: Aspect` constrains every field of a row, including open tails.
  These constraints can be forwarded through generic calls and used by
  conditional implementations.
- `where all R: Copy` is needed to use an abstract row more than once; passing it on by
  value needs no bound (RFC-0179).

**Record aspects:**

- Eligible records provide field-wise built-in `Copy`, `Display`, and `Clone`.
  `Display` prints fields in label order and preserves nominal record names.
- Record `Clone` clones each field, respects custom field implementations, and
  also supports eligible residuals (`metel-core#1350`). A regular struct does not
  acquire `Clone` merely because its fields implement it.
- Field-wise record `Eq`, `Hash`, and `Ord` are deferred; they are not part of
  this release.
- A generic `all R: Clone` bound grants `Clone` on an open-row record, and field-wise `Clone`
  works on a record imported from another module (`metel-core#1420`, `#1421`). Field-wise
  bounds on a borrowed open-row parameter are no longer rejected as unused
  (`metel-core#1412`).
- A nominal residual coerces to its row-conditional aspect object (`dyn`), and a
  let-polymorphic closure that captures a nominal residual runs instead of raising `I0010`
  (`metel-core#1413`, `#1411`).
- The remainder bound by a record rest pattern is anonymous at runtime too, so aspect dispatch
  on it follows its static type rather than the brand it came from (`metel-core#1446`).

**Generic definition checking (RFC-0173, `metel-core#1364`):**

- Declared type parameters are rigid in function and method bodies, including
  enclosing struct/impl parameters, closures, and nested generic functions.
  Concrete implementation arguments remain concrete.
- Generic bodies may use only the fields, methods, associated-type bindings,
  and row facts granted by their declared bounds. Bound forwarding and
  conditional-method visibility are checked at the definition.
- Rigidity diagnostics identify the offending expression. A disagreement
  between generic definition checking and construction is an internal error,
  `I0010`, rather than an ordinary user type error.
- Bounded method lookup substitutes the aspect's declared type arguments,
  including inherited struct bounds (`metel-core#1424`). Generic methods are
  rejected through `dyn` receivers, including annotated local aggregates
  (`metel-core#1427`).
- Opt-in generic-body move checking retains concrete associated-type bindings
  and structural row entitlements during reconstruction, closing two concrete
  analysis skips tracked under `metel-core#273`.
- Generic ownership reconstruction retains symbolic return-type context for
  return-only parameters, allowing nested zero-argument generic calls to be
  analyzed without defaulting the missing context (`metel-core#273`).
- Opt-in move checking now consumes supported retained abstract free-function
  and impl-method bodies directly, including unused definitions, declared `Copy`
  and field-wise row bounds and their derived remainders, borrowed calls, array
  reads and writes with typed indices, structural record destructuring and owned
  remainders, and exact-type annotated locals. The retained bodies also cover
  written callable boundaries with capture effects, read-copy and
  sized-array-to-view conversions, explicit generic call arguments, bounded
  generic aspect-method calls, blanket generic impl targets, record-pattern
  matches over declared row bounds, numeric compound assignments, projected
  restoration, and loop-carried moves, including exact-type value-producing loops and
  unguarded matches with resolved literal, wildcard, whole-binding and enum
  patterns. Pattern bindings retain their definition-time types and identities;
  the scrutinee is evaluated once.
  Static and unit-variant paths, contextual literal array indices and built-in
  array length retain their definition-time operations. Row destructuring follows
  synthesized row equalities and chained or alternate decomposition equations.
  Associated types used only inside a body retain their declared ownership bounds.
  Nominal ownership facts retain unrestricted `Copy`/`Drop` impl coverage and
  resolved aspect identities, including imported aliases. Conditional or negative
  candidates prevent unproved destructor-absence claims.
  Conditional nominal impls with ordinary target parameters and inline or `where`
  aspect bounds can be proved or disproved directly from retained definition grants,
  including explicitly negative bounds and reordered impl parameters. Applicable
  negative overrides take precedence; unknown conditions do not prove destructor absence.
  Indexed writes preserve target-input effects and
  the interpreter's RHS-first evaluation order. Method definitions preserve inherited grants and
  borrowed-receiver ownership rules.
  Nominal receivers retain their resolved declaration identity during inference,
  allowing abstract ownership checks of consuming generic methods.
  Conditional method variants retain distinct body and local binders instead of
  falling back solely because their runtime method-group symbol is shared.
  Calls retain the receiver mode of the selected variant, including disjoint
  implementations that differ between borrowing and consuming `self`.
  Expanded inherited defaults on nominal and record targets retain separate definition-time
  fact snapshots and lexical identities, so ownership checks unused defaults
  without mixing type or Copy evidence across implementations or modules.
  Record-target aspect methods retain definition-local ownership bodies even
  without callers, preserving the distinction between nominal receivers and
  their field rows and supporting method-generic name shadowing.
  Direct closure environments retain explicit and implicit capture-entry
  ownership through local aliases and nested captures, rather than relying on
  provisional callable types. Closure free-use collection now includes nominal
  literal fields and local record-projection sources.
  Let-polymorphic closures (`let f := |x| ...`) carry retained abstract bodies as well,
  and the symbolic reconstruction path that move checking used before is removed
  (`metel-core#273`).
- `--move-check` now fails with `I0011` when it cannot analyze a generic body, instead of
  printing a warning and succeeding, so a passing run has checked every body
  (`metel-core#273`). `I0011` is distinct from `T0019`: nothing was shown to be moved.
  Operators on unannotated parameters are retained in abstract bodies.
- A generic function that calls an overloaded function now runs: the standard `assert`
  (one- and two-argument forms) and a module's own overloads resolve from the defining
  module's overload table when the body is reconstructed, instead of failing with `I0010`
  (`undefined name`). Under `--move-check` such bodies are analysed too (`metel-core#1433`).
- Fields of a generic struct whose declared type mentions no type parameter now give their
  initializers a type hint, so `B { n = 1, v = 2 }` works for `struct B<T> { n: u64, v: T }`
  (and for `u8`, `i32` and `f32` fields) instead of failing with the internal error `I0001`.
  Fields that mention a parameter stay unhinted, and a real mismatch is still `T0001`
  (`metel-core#1438`).
- A generic struct literal now takes a type parameter that no field mentions (a phantom
  parameter) from its annotation, so `let w: Witness<T> := Witness { count = 2 };` type-checks
  in ordinary code and in a generic body, instead of failing with `T0002` (and `I0010` when
  the body was reconstructed). An unannotated literal still reports `T0002`, and a
  mismatching annotation still reports `T0001` (`metel-core#1432`).
- A closure with no capture list that captures a value of a generic type without a `Copy`
  grant is rejected at its definition with `T0026` (spec `legality-6`), for declared
  parameters without a `Copy` bound and for unannotated ones such as
  `let f := |a| { |b| { (b, a) } }`. Before, it was accepted unless a non-`Copy`
  instantiation existed (`metel-core#273`).
- Operators on bare type parameters remain unsupported (`T0005`); this release
  does not introduce operator-to-aspect desugaring.

**Empty row residuals (`metel-core#1398`):** Moving the last non-`Copy` field
retains an empty residual rather than restoring the original type. Removed-field
reads consistently report `T0003` with or without move checking. Empty residuals
can be passed and returned, retain nominal brands, and widen on field reassignment;
`Name.{}` names an empty nominal residual type.

Owned closure capture checking uses the source's type at closure creation, so a
mutable `once` closure may restore an empty or partial nominal residual. Explicit
owned captures still consume non-`Copy` sources even when unused or shadowed
inside the body (`metel-core#1409`).

**Row remainder construction (RFC-0178, `metel-core#1399`):**

- Destructuring a row consumes its source only once under move checking,
  including equation-derived remainders and discarded fields (`metel-core#1407`).
- Record patterns can bind the owned remainder with `..name`; record literals can spread
  one owned row with `..expr`. Generic row facts determine the remainder type and prove
  spread-label absence. Spreading through a reference is allowed only when the row is
  `Copy`.
- Equation-derived remainders retain their declared open tail in free-function and
  impl bodies. Generic typestate methods can remove a field, construct the derived
  result, and reverse the transition with a row spread. Exhaustive record patterns
  also destructure public nominal records with generic row fields.
- Destructuring `let` supports remainder bindings, including mutable bindings.
  Explicit discard patterns can discard owned non-`Copy` fields; a bare `..`
  discards remaining fields without binding a remainder. Spread labels cannot
  overwrite explicit fields.

**Array syntax and inference (`metel-core#1291`, `metel-core#1296`):**

- Array types use `[T]` and `[T; N]` instead of postfix `T[]` and `T[N]`
  (RFC-0171).
- Array literals infer sized array types by default: `[1, 2, 3]` infers
  `[i64; 3]`. Aspect lookup preserves the sized receiver while allowing
  applicable structural array implementations. Diagnostics spell array views as `[T]`
  (`metel-core#1448`).

**Iteration and method dispatch fixes:**

- Empty nominal residuals can be restored after parameter passing and local
  rebinding, including through captured callbacks (`metel-core#1406`). Missing
  fields and wrong field types remain rejected; generic residual field types
  remain distinct between instantiations.

- Explicit closure capture lists are checked inside generic definitions before
  any call. An omitted local capture reports `T0026` at the definition instead
  of escaping to runtime reconstruction as `I0010` (`metel-core#1405`).
- Generic ownership analysis preserves symbolic row tails and their declared
  field-wise and absence bounds when forwarding rows through closures, instead
  of skipping reconstruction with `T0002` (`metel-core#1405`).
- `List<T>` implements `Iterable<T>` and works in `for in`, with independent
  cursors for nested iteration (`metel-core#871`).
- Generic aspect methods execute with their own type arguments rather than
  failing with `I0009` (`metel-core#1365`). Generic aspect defaults retain their
  aspect parameters and associated-type bindings.
- Same-named methods in disjoint conditional implementations dispatch using
  the receiver's arguments. Overlapping duplicate methods are rejected with
  `T0034` (`metel-core#1322`).
- Conditional row-method diagnostics explain missing fields and incompatible
  field types. When disjoint candidates are viable, diagnostics report all
  viable requirements (`metel-core#1386`).

**Error classification (RFC-0167, `metel-core#991`):**

- Runtime failures that indicate compiler/interpreter invariant violations are
  classified as internal errors. Retired runtime codes remain reserved.
- Invalid `main` entry points are rejected with `T0031` before user code runs.
- `Char::from` with an invalid Unicode scalar reports the runtime error `R0016`
  with a source location, rather than internal error `I0006`
  (`metel-core#1297`). It does not yet return a `Result`.

## v0.13.1

**Released 2026-09-27.** No language syntax changes. This
release closes a class of cross-module identity-collision bugs and ships the
frontend tooling APIs `metel-lsp` v0.1.0 is built on.

**Cross-module name-collision fixes:**
- Field access on a struct value whose type shares a name with another module's
  struct no longer resolves against the wrong module's field set (`metel-core#1222`).
- `--move-check` no longer silently skips a generic function body that accesses a
  row-bound field or calls certain bound methods — a real use-after-move in such a
  body is now reported instead of passing (`metel-core#1226`).
- Two `impl` blocks for different instantiations of the same generic type no longer
  share one method identity, where the last `impl` processed silently won for every
  instantiation (`metel-core#1228`).
- A batch of narrower same-name collisions found by adversarial review of the
  underlying identity work, all sharing the same root cause and closed structurally
  rather than patched individually: a generic function body reconstructed at a call
  site dispatching a same-named static method from the wrong module
  (`metel-core#1120`); a structural `extend<T> T[]: Aspect` and a literal
  `extend Array: Aspect` colliding under one synthetic identity key
  (`metel-core#1121`); enum-variant pattern matching comparing bare source-spelled
  strings instead of the variant's own identity (`metel-core#1128`); generic call
  bound-checking silently accepting a same-named type from the wrong module
  (`metel-core#1129`); cross-module aspect-method-ambiguity checking rejecting valid
  programs over a shared method name (`metel-core#1136`); an opaque
  `extends Aspect` return type losing its identity in early inference
  (`metel-core#1137`); and an `(as Target)` cast dispatching its `From` impl by bare
  name instead of identity (`metel-core#1145`).

These are the closing slice of `metel-core#1047`, the binding-identity /
resolved-IR unification: every compiler phase now carries a binding's, type's, or
member's own resolved identity forward instead of re-deriving it by name after
inference, which is what made this whole bug class possible in the first place.

**Performance:**
- Type-checking time no longer grows quadratically with the number of functions in
  a module (`metel-core#1232`).

**Tooling API (`metel-frontend`):**
- New in-memory `SourceProvider` and `pipeline::run_source` entry point for running
  a program from a string, not just a file path (`metel-core#1005`).
- New non-evaluating analysis API producing a typed module graph without running
  the program, editor-diagnostic collection that doesn't abandon analysis at the
  first error, and position queries for hover / go-to-definition
  (`metel-core#1044`, `metel-core#1045`, `metel-core#1046`) — the frontend surface
  `metel-lsp` v0.1.0 is built on.

## v0.13.0

**Released 2026-09-06.** The closure cluster lands — pipe notation, capture lists, the
`once` / `var` qualifiers, and capture-by-move as the default — alongside move-only
written function types, move-triggered row narrowing and widening, `dyn Aspect`
existentials, transparent type aliases, struct pattern matching, and the `:=` walrus for
kept bindings. The `Since v0.13.0` / `Changed in v0.13.0` markers throughout the spec
date to this release.

**`:=` for kept bindings (RFC-0136):**
- A `let` / `var` binding, an associated-type definition, and a plain assignment now use
  `:=` in place of `=` — `let x := 1;`, `var n := 0;`, `n := n + 1;`. The bare `=` in
  those positions is a `P0001` parse error: a hard switch, no transition alias. `:` still
  introduces a type annotation (`let x: i64 := 1`); `=` is kept for struct-field init
  (`P { x = 1 }`), keyword arguments, associated-type bindings in a bound
  (`Deref<Target = Node>`), the compound operators (`+= -= *= /= %=`), and `==`.
- The whole corpus migrated in the same change via an AST-driven rewriter that splices
  `:=` at each target `=` token's byte span in the parse tree — never a text
  substitution: every `.mtl` fixture, `stdlib/core.mtl`, and the inline-Metel test
  strings (`metel-core#804`).

**Pipe notation for closures and function types (RFC-0154):**
- A closure literal and a function type are now written with a pipe-delimited parameter
  list: `|x, y| { … }` and `|A, B| -> C`, replacing `(x, y) -> { … }` and `(A, B) -> C`.
  `(...)` is freed for grouping and (RFC-0151) tuples/records. It is a hard switch —
  the parenthesized spelling is a parse error.
- On a closure **literal** the `->` is written only when a return type is: `|x| -> i64 {
  … }` annotated, `|x| { … }` inferred, `|| { … }` nullary. This supersedes RFC-0041's
  rule that `->` precede every body — the `|...|` delimiters do that disambiguation now.
  Return-type inference from the body is unchanged.
- In a written function **type** the `->` and return type stay mandatory: `|i64| ->
  String`, nullary `|| -> String`. `once` / `var` qualifiers and `&` / `&var` prefix it
  as before (`&var once var |T| -> U`).
- `->` is right-associative, so a nested function type (`|A| -> |B| -> C`) parses
  unambiguously; parenthesizing it is a style recommendation, not a rule.

**Closure capture lists and qualifiers (RFC-0050, RFC-0134, RFC-0153, RFC-0157):**
- A closure that uses an outer binding **captures** it; a non-`Copy` capture, or one
  taken by reference, must be named in an explicit **capture list** before the pipes:
  `[total] |n: i64| { … }`, `[&cfg] || { … }`, `[&var acc] var |x| { … }`. A bare `Copy`
  binding needs no entry; the list is required the moment a move would otherwise occur
  (RFC-0050, `metel-core#926`).
- `[x]` moves `x` in (or copies it if `Copy`), `[x.clone()]` takes an independent copy,
  `[&x]` / `[&var x]` capture a reference. Capture defaults to **by move** for a bare
  non-`Copy` binding (RFC-0157 D5); RFC-0006's per-call environment re-clone is gone —
  the environment is moved in once and read or mutated in place.
- An optional qualifier before the pipes states how the closure uses its captures:
  **`var`** mutates one (assigns a by-value capture, takes `&var` of one, or calls a
  `&var self` method), **`once`** consumes one and may then be called only once,
  unqualified reads only. `[&var x]` implies `var`. There is no `Fn` / `FnMut` /
  `FnOnce` to reverse-engineer — the list and the qualifier are the contract
  (RFC-0134 / RFC-0153, `metel-core#927` / `#929`).
- Re-entering a `var` closure through the *same value* while a call on it is in progress
  is a runtime error (`R0015`). `dyn Callable` and a `Callable` bound are **not** in this
  release — deferred in full to RFC-0161 (v0.13.1).

**Type aliases (RFC-0160):**
- `public? type Name := T;` gives an existing type a name — `type Bytes := List<u8>;`,
  `type Handler := once var |Request, &Config| -> Response;`. The `:=` separator is
  RFC-0136's kept-binding form, matching an associated-type definition.
- An alias is **transparent**: erased to its right-hand side before name resolution and
  type checking, with no nominal identity. `Pair<i64, boolean>` and `(i64, boolean)` are
  the same type, accepted in the same positions and satisfying the same bounds. An alias
  defines no impl, so there is no coherence concern.
- May be parameterised (`type Pair<A, B> := (A, B);`) and may reference another alias. An
  alias use must supply exactly the declared number of type arguments — a mismatch is
  `T0004`. A recursive alias, direct or chained, is `T0003`: a transparent alias must
  expand to a finite type; use a `struct` / `enum` for a genuinely recursive shape.
- `type` inside an `aspect` / `extend` block is still an associated-type definition —
  position, not a keyword, tells the two apart; `type` adds no new reserved word.
- Allowed **at module scope or inside a function / block body**. A block-local alias is
  never exported, may name the enclosing function's generic parameters, and shadows an
  outer alias of the same name for the rest of its block.
- A module-level `public` alias **crosses module boundaries** — imported by name, under a
  rename, through a glob, or re-exported by an intermediate module (`export shapes::{Vec2};`,
  one hop), and referenced with a qualified path (`geometry::Vec2`); every spelling
  resolves to the same erased type. Naming a non-`public` alias from another module is
  `T0009`, the same as any other private item.
- Expansion reaches every type position, including annotations nested inside expressions —
  a closure parameter annotation, a cast, an ascription, a turbofish — and an alias for a
  plain named type also stands in for that name in **value and pattern position**: a
  struct literal (`P { … }`), a record projection (`P.{ … }`), an enum-variant path
  (`D::Variant`), a `match` pattern.

**Written function types are move-only (RFC-0166):**
- Every syntactically written `|T| -> U` type node — in a parameter, a `let` / `var`
  annotation, an ascription, a declared return, a struct / enum field, a written aggregate
  element, a generic argument, an alias body, an aspect method signature — now has concrete
  **move-only** by-value use-multiplicity (RFC-0134's third axis, which the surface still
  cannot spell). A value of a written function type may be called (subject to its `once` /
  `var`) and moved, never duplicated by value.
- A function value the compiler proved copyable — a named function, a capture-free closure,
  a closure whose captures are all `Copy` — is **accepted into a written function-type slot
  by moving** (`map(add_one)` still type-checks). Its copyability is not carried by the
  written type and is not re-derived downstream: a parameter, or a value returned through a
  written function return type, is move-only for the receiver regardless of what flowed in.
- Below the first function-type level the by-value use axis now matches **exactly**, as
  `once` / `var` already do — the one `nested_fun_axes_match` exception that let a written
  nested function type reconcile with an inferred `Copy` one is removed.
- This is a **checked-mode** change: a body that used a bare-typed callback by value more
  than once (`let a := f; let b := f;` for `f: |T| -> U`) is now a use-after-move under
  `--move-check`. The default evaluator still deep-clones, so such a body keeps running
  until move-checking is on. There is no `copy |T| -> U` spelling to opt back out — that,
  and a distinct "capability unknown" state, are deferred to RFC-0163 (v0.17.0), which
  refines this move-only state rather than replacing it. No keyword is reserved.

**Move-triggered row narrowing and widening (RFC-0137 slice 2, RFC-0117):**
- Moving a non-`Copy` field out of a **struct** value now narrows that value's *type* to a
  residual of the same brand — `let n := h.name;` makes `h` a `Handle.{ fd }` — not just
  compiler-internal move-tracking state (RFC-0137 slice 1, metel-core#857, added the
  residual type and branded projection; this slice makes a partial move produce one). The
  residual an explicit projection `h.{ fd }` yields and the one a partial move yields are
  the same type, interchangeable at a `Self.{ fd }` parameter.
- **Anonymous records narrow too (RFC-0117, metel-core#789):** `let x := r.left;` for
  `r := { left = …, right = … }` makes `r : { right: i64 }`. A whole-value use afterward is
  a plain `T0001` at type-check time — the ordinary record-shape mismatch, since a narrowed
  record has no distinct type marker the way a struct residual's brand gives one. A `Copy`
  field read by value does not narrow.
- Using a narrowed value where the whole brand (or a wider row of it) is required is a
  plain type error at inference time now, not only a `--move-check` finding: `T0001` "a
  partially-moved `Handle` (now `Handle.{ fd }`) cannot be used where the whole `Handle` is
  required". Every still-present field stays readable; re-projecting a residual for a field
  it still holds works, and a full-width projection normalizes back to the plain struct
  type.
- Reassigning a moved-out field of an **owned** binding (`var h; …; h.name := "y";`) widens
  the type back to the whole brand. Widening does not re-check any constructor invariant —
  ordinary field reassignment already bypasses one, independent of this feature.
- Narrowing is path-sensitive across `if` / `match` arms (metel-core#958): each arm forks
  from the state before the construct, and the arms join afterward — a later arm never
  sees an earlier arm's partial move, and a move on any arm narrows the binding for the
  code after the construct (the join is the union of the arms' moves). A loop-carried
  *use* that only becomes invalid on a later iteration is still surfaced by `--move-check`
  rather than as a narrowing type error.
- `--move-check` is narrowing-aware (metel-core#950): a whole-value use of a binding **at
  its narrowed type** — moving it, binding it, passing it where its row matches — is no
  longer flagged as a partial-move violation.
- `Drop`-dispatch against a narrowed residual (RFC-0137 §5) is a separate v0.14.0 slice —
  it needs a narrowed `drop` receiver (RFC-0109 / RFC-0147), and until then a `Drop` type
  still cannot be partially moved at all.

**Struct pattern matching:**
- A named struct can now be matched with a struct pattern (`Point { x, y }`,
  `Token { kind, span, .. }`) — RFC-0032 §4/§5 and RFC-0034 §5's own worked examples used
  this syntax, but no form of it actually worked: a bare `{ field }` record pattern only
  ever unified against an anonymous/structural record type, never a named struct
  declaration, so matching one failed with `T0001` regardless of field names
  (`metel-core#753`, `metel-core#755`). A struct pattern binds each named field to a
  local of the same name; a trailing `..` omits the rest, and is required whenever the
  pattern doesn't name every field. Outside the struct's declaring module, naming a
  private field in the pattern is rejected with `T0009`, the same as construction — `..`
  must be used to skip it instead. Field sub-patterns (`Point { x: 0, y }`) are not part
  of this — only bare field-name bindings are supported, matching what the grammar
  actually accepts.
- A record pattern's trailing `..` (`{ x, .. }`) now works against a row-bounded generic
  type parameter (`<record T: { x: f64, .. }>`), reading the fields it names and
  discarding the rest — closing the one gap #645 left open (`metel-core#646`). It's
  required to match an open bound at all, since the bound's full field set isn't known;
  for a closed bound it's optional sugar, but the pattern must still name every field the
  bound lists without it. Naming a field the bound doesn't list is still rejected,
  `..` or not.

**Aspect objects — `dyn Aspect` (RFC-0008):**
- `dyn Aspect` is an existential: some concrete type that implements `Aspect`, with the
  type erased. Written in type position (`let s: dyn Shape`), behind a reference
  (`&dyn Shape` / `&var dyn Shape`), and as a type argument (`List<dyn Shape>`). Method
  calls dispatch dynamically at runtime (`metel-core#865` / `#866`).
- Any value whose type implements `Aspect` **coerces** to `dyn Aspect` at an expected
  `dyn` position — an argument, a `let` with a `dyn` annotation, an array or `List`
  element. Coercion requires the aspect to be **object-safe**: no open associated type,
  no `Self`-by-value receiver or `Self` return, no generic method (`metel-core#870`).
- A `List<dyn Aspect>` / `dyn Aspect[]` holds values of different concrete types at once;
  a heterogeneous array literal infers each element against the declared `dyn` element
  type rather than against the other elements (`metel-core#864` / `#872`).

**Error codes (breaking):**
- `R0012` was a phantom — the `?`-on-non-`Result` case it named is caught at compile time
  as `T0001`, so it could never be raised. It is removed and the runtime codes above it
  shift down one: `R0013`–`R0016` become `R0012`–`R0015` (assertion failed; `yolo` on
  `None` / `Err`; `panic`; re-entrant `var` closure). Code or fixtures citing the old
  numbers must be updated (`metel-core#983` / `#1000`).

**Syntax (breaking):**
- A `match` expression's scrutinee must now be parenthesized — `match (x) { … }` — the
  same as `if` / `while` / `for` / `for`-in, all of which already required it. The bare
  `match x { … }` form is a parse error (RFC-0156, `metel-core#701`). A tuple scrutinee's
  own parentheses satisfy the requirement (`match (a, b) { … }` is unchanged), as does the
  unit literal (`match () { … }`). Every `match` in the spec, tutorials, stdlib, and
  fixture corpus was migrated in the same change with an AST-driven rewriter; only the
  bare form was touched.

**`extends Aspect` (RFC-0130):**
- The anonymous aspect-bound spelling in the two positions that permit it — a function
  parameter (RFC-0035) and a function return (RFC-0037) — is now `extends Aspect`, not
  `impl Aspect`: `fun draw(s: extends Shape)`, `fun make() -> extends Shape`. A pure
  lexical rename with zero semantic change; it finishes the one spot the RFC-0098 keyword
  sweep missed, the sweep that also gave `impl` → `extend`, `pub` → `public`, and
  `mut` → `var` (`metel-core#801`).

**Fixes:**
- `Self::AssocType` and `Self.{ field }` now resolve inside an `extend` block's own
  method signature *and* body, everywhere an ordinary bound generic parameter's own
  projections already do — including a body-internal `let x: Self::Item = ...;`,
  which previously had no route to resolve `Self` at all, and a generic function
  returning a projection (`fun unwrap<T: Container>(c: &T) -> T::Item`), which
  previously only inferred correctly when the caller also checked the result against
  an expected type (`metel-core#740`, `metel-core#774`). Architecturally, `Self` is
  now bound as the impl-block method's own type parameter for the whole of its
  inference, pinned to the concrete target type, rather than re-resolved ad hoc at
  each position that happens to need it — the previous, narrower fix (which covered
  only param/return-type position) kept surfacing the same class of gap one call site
  at a time. Investigating this also found and fixed a real, `Self`-independent bug:
  `let x: T::AssocType = ...;` for an *ordinary* bound generic `T` inside a generic
  function's own body never resolved either, for the same underlying reason.
- An array literal with no expected type now defaults to `T[]` (a borrowed view), not
  `[T; N]` (a sized array) — matching the reading recorded on RFC-0053's qualified status
  (2026-08-12) but not implemented until now. Fixes `println([1, 2, 3])`, which
  `declarations.md`'s own worked example claimed compiled but didn't (`metel-core#715`).
  An array literal with an explicit `[T; N]` or `T[]` annotation, or one whose type is
  otherwise propagated (a `let` annotation, a struct field, a function parameter), is
  unaffected — this changes only the no-annotation fallback.
- A generic method's own bound (`fun describe<U: Aspect>(self, x: U)`), declared inside
  an `extend` block, is now recognized and enforced. Previously it was silently dropped
  whenever the target itself had no generics of its own: calling a bound-required
  method on the parameter from inside the method's own body failed with a confusing
  `cannot infer receiver type` error even though the bound was declared right there, and
  — separately — an argument that didn't actually satisfy the bound was never rejected
  at the call site at all, only failing later as an internal error when the method body
  was reconstructed at call time (`metel-core#746`).
- A call with an explicit turbofish type argument (`identity::<i64>(x)`) now rejects an
  argument that doesn't actually match the pinned type, the same way an inferred call
  already does. Previously the pinned type was never checked against the arguments at
  all — `identity::<i64>("hello")` compiled and ran, silently keeping the string value
  untouched instead of reporting a type error (`metel-core#775`). An unsuffixed numeric
  literal passed to a turbofish call is unaffected — it still adopts the pinned type
  (`clamp::<i32>(5, 0, 10)` still works); this changes only genuinely mismatched
  arguments.
- A generic function can now be referenced as a value, not just called directly —
  bound with a bare, unannotated `let` (`let alias = identity;`, staying polymorphic
  across that binding's own later uses, the same guarantee an unannotated closure
  literal already had), and passed as a higher-order argument whose receiving
  parameter position is itself concrete (`apply(identity, 3)`). Works identically for
  a nested generic function, not just a top-level one. Previously any non-call
  reference to a generic function was rejected outright, contradicting
  `functions.md`'s unqualified first-class-functions claim (`metel-core#736`,
  RFC-0138). Referencing one where nothing pins down a concrete instantiation —
  passed to a parameter that is itself still generic in the callee, or with no
  expected type at all outside a `let` — is still rejected; RFC-0138 tracks that
  remaining gap.

## v0.12.1

**Released 2026-08-09.** Interpreter-only patch release — no spec changes.

**Negative aspect bounds:**
- A negative bound (`T: !Aspect`) is now enforced for every structural type — tuples,
  fixed-size arrays, and references — not just named types and primitives. A `Copy`
  tuple, array, or reference previously satisfied `T: !Copy` silently, since the check
  never ran for anything without a nominal or primitive type name.

**Aspect implementations:**
- An aspect implementation must contain exactly the methods its aspect declares; extra
  type-specific methods belong in an inherent `extend` block. Missing required aspect
  methods now report the aspect-bound error code instead of undefined-name.
- An aspect implementation's methods must also match the aspect's declared signature —
  arity, parameter types, and return type. A mismatch is now rejected instead of
  silently accepted.

**`impl Aspect` position:**
- `impl Aspect` written anywhere other than a function parameter or return type — a
  `let`/`var` annotation, a struct or enum field, a cast target — is now rejected
  instead of silently becoming a phantom nominal type and surfacing later as an
  unrelated, confusing unification failure.

**Loop control flow:**
- `break`/`continue` with no enclosing loop is now rejected at compile time instead of
  reaching the evaluator as an internal error. This also closes a live miscompilation:
  a `break`/`continue` inside a closure body no longer escapes past the closure's own
  call boundary to terminate whatever loop happens to be running when the closure is
  called.

**Nested function hoisting:**
- A nested `fun` declaration can now be called before its own textual declaration
  point within the same block, and two nested `fun`s can call each other regardless
  of declaration order — matching the spec's documented hoisting semantics, which the
  typechecker already accepted but the evaluator did not enforce. Previously this
  failed at runtime with `undefined variable` naming the nested function itself, even
  on a program that typechecked cleanly; top-level functions were never affected,
  only ones nested inside a block.

**Generic diagnostics:**
- A generic struct field's type, when recoverable from an unsuffixed numeric literal
  (e.g. `Pair { first = 1, .. }.first`), is now correctly propagated to method-call and
  string-concatenation dispatch. This previously failed with "cannot infer receiver
  type" even though the same value's type was already recoverable through arithmetic or
  an explicit annotation.
- Diagnostics that named a raw internal type variable (`?t18`) now show the type's own
  declared generic parameter name where one exists — for struct, enum, function, and
  method generics alike — falling back to a stable, message-local placeholder (`?1`,
  `?2`, ...) rather than an id that changed whenever unrelated code elsewhere in the
  file did.

**Row bounds:**
- `p.x` now resolves through an abstract, row-bounded generic type parameter
  (`<record T: { x: f64, .. }>`) for any field the bound explicitly lists, open or
  closed, on both the read and write sides. This previously fell through to a generic
  "add a type annotation" error that no annotation could actually fix. Reading a field
  an open bound does *not* list is still unsupported.

**Move checking:**
- `--move-check` now rejects moving a value out of a reference at every position, not
  just a by-value `self` method call, its original scope. General assignment
  (`let x: B = *r;`), by-value argument passing (`f(*r)`), and a plain field read
  through a reference receiver with no explicit `*` at all (`self.field` inside a
  `&self` method, `r.field` for any reference-typed `r`) are all covered now, uniformly.
  A reference only ever grants access, never ownership; a `Copy` pointee is unaffected.
  Reading a reference directly into a differently-typed local (`let x: T = r;`, with no
  field, index, or `*` at all) was a distinct gap, fixed separately — see "Read-copy"
  below.

**Primitive `extend` targets:**
- `Self` as a return type now works on a primitive `extend` target (`extend i64 { fun
  identity(&self) -> Self { ... } }`) — previously this failed to compile with a
  confusing "cannot unify i64 with i64", since `self`'s parameter type and the `Self`
  return annotation resolved to two different internal representations of the same
  primitive. `String` now implements `Clone`, the fix this was blocking.

**Read-copy:**
- Reading a non-`Copy` value out of a reference via read-copy (`let x: T = r;`,
  `return`/`break`, a tail expression, or explicit ascription, where `T` differs from
  `r`'s reference type) is now a hard, always-on type error (new code `T0024`) instead
  of silently duplicating the value. This `Copy` requirement was part of the reference
  design from the start; it was never actually implemented. Unlike the move-checking bullet
  above, this is enforced unconditionally — it isn't gated behind `--move-check`, since
  it's a type-safety question rather than an ownership-discipline migration.

**Array views:**
- Index assignment through `T[]` (an immutable, non-owning array view) is now its own
  error code rather than being classified as "annotation required" — the type is
  already fully known at the point of assignment, and no annotation could have fixed
  it.

**Module system:**
- A `root`/`self`/`super`-qualified path is now valid in type-annotation position, not
  just as an import path or a value/constructor expression — matching the spec's claim
  that fully-qualified paths are valid anywhere a name is expected. Previously such an
  annotation failed outright with `unknown type`.
- A module reachable only through another module's `export` declaration — with no
  `import` anywhere pulling it in directly — is now actually loaded. The module graph
  builder previously followed only `import` declarations, even though `export` shares
  the identical path syntax, so a module reachable solely via re-export was never
  parsed at all; even a direct `import` bypassing the re-export failed with
  `unknown struct`/`unknown enum`/`name does not exist`.
- A bare or `self`-rooted path written inside a non-root module (`parser.mtl`) now
  resolves against that module's own submodule directory (`parser/`) first, when a
  matching file exists there, falling back to the previous sibling-relative
  resolution otherwise. `parser.mtl` can now `export`/`import` its own
  `parser/ast.mtl` submodule with a bare `ast::Ast` or `self::ast::Ast`, not only a
  fully `root`-qualified path.
- An import alias (`import path::Name as Alias;`) now works as a type annotation and
  as a struct-literal constructor, not just as an ordinary value — previously only
  the original, un-aliased name worked in either position, even though the alias
  worked everywhere else.
- A glob-imported re-export (`import facade::*;`, where `facade` re-exports a name
  from elsewhere via `export`) is now correctly bound at runtime. It previously
  typechecked — visibility already counted a re-export as part of the providing
  module's public surface — but failed at runtime with `undefined variable`; an
  explicit, non-glob import of the identical re-export worked correctly. The same gap
  existed, and is fixed the same way, for a re-exported type referenced through a
  glob import.

**String interpolation:**
- A string literal nested inside a `${...}` interpolation (e.g.
  `"${if (true) { "yes" } else { "no" }}"`) now parses correctly. The outer string's
  own lexing previously terminated at the first unescaped quote inside the
  interpolation, with no awareness that the quote belonged to a nested string,
  misparsing everything that followed it.

**Diagnostic and value formatting:**
- A mutable reference now prints as `&var` in diagnostics and value output, not `&mut`
  — a spelling the language does not have.
- A diagnostic message no longer embeds an issue-tracker number. The one place this
  happened — the `extend` rejection for a structural target — is fully actionable
  without it, and a tracking number in a string a user might paste into a bug report
  is exactly the kind of thing that goes stale silently once the number stops meaning
  what it meant when the message was written.

**Documentation:**
- Corrected the public reference to distinguish implemented anonymous records and
  references from planned named records and linear values.
- Corrected `spec/types.md`'s claim that `extend` on an array target fails the same way
  it does for tuples and records — it doesn't; arrays support a local aspect `extend`,
  matching `spec/declarations.md`. Only the array claim was stale; the
  tuple and record claims were accurate.

## v0.12.0

**Released 2026-08-03.** The spec's `Since v0.12.0` / `Changed in v0.12.0` markers
refer to this entry.

**Anonymous records:**
- Closed, anonymous, exact-shape, structurally typed product types: `{ x: f64, y: f64 }`
  as a type, `{ x = 1.0, y = 2.0 }` as a value, and `Handle.{ fd }` to project a nominal
  type's row.
- Structural identity is order-insensitive — `{ x: i64, y: i64 }` and `{ y: i64, x: i64 }`
  are the same type.
- Records are **exact**: unification requires the same label set, and there is no width
  subtyping. A record with an extra field is a different type, not a subtype.
- Duplicate labels are a parse error.
- A bare `{ x }` or `{ x = e }` where a block may appear is still a **block**. Write a
  record there in parentheses — `({ x = e })`; the diagnostic says so at the point of use.
- Records satisfy `Send`/`Sync` by field composition, but carry no impl-based aspect.
  Inherent methods, non-local aspect impls, and a custom `Drop` on a record are rejected.
- Not yet available: chained and pattern projection, narrowing, record conversions, named
  records, and open rows.

**Row bounds:**
- A bound may be a bare row, constraining a type parameter by the fields it carries rather
  than by an aspect:

  ```metel
  fun magnitude<record T: { x: f64, y: f64, .. }>(p: T) -> f64
  fun labels<record T>(x: T) -> Symbol[]
  fun f<record T: { x, y: f64, .. }>(p: T)
  fun h<T>(p: T) where record T: { x: f64, .. }
  fun send<record T: !{ token }>(t: T) -> i64
  ```

- Only records satisfy a row bound. A struct never does, and the diagnostic says why.
- A closed row (no `..`) requires exactly that label set; an open row requires at least it.
- A field may omit its type to constrain the label alone. There is no `_` wildcard.
- **Negation is per listed field, not the complement of the whole row.** `!{ x: f64 }` is
  satisfied by a record whose `x` is an `i64`; `!{ x }` rejects the label outright.
- A row bound on a parameter that is `record`-kinded in neither the parameter list nor the
  `where` clause is an error that names the fix.

**Ownership — partially available, and off by default:**
- The `Copy` and `Drop` aspects are declared in the standard library. `Copy` is implemented
  for the twelve numeric primitives plus `boolean` and `Char`.
- Structural rules: a tuple is `Copy` iff every element is, a fixed array iff its element
  type is, `&T` is `Copy`, and `&var T` is not.
- A struct may implement `Copy` only if every field is; an enum only if every payload in
  every variant is. The diagnostic names the offending field or payload.
- `Copy` and `Drop` are mutually exclusive, rejected in either declaration order and also
  when two overlapping conditional impls would give one instantiation both.
- **Move checking is available but off by default.** Pass `--move-check` to enable it.
  Nothing in the language moves without that flag; the default remains copy-on-assign.

  With it enabled:
  - Loop bodies are analysed to a fixed point, so a move inside a loop is visible to the
    next iteration. The diagnostic says which iteration it means:
    `` `s` was moved here on an earlier iteration ``.
  - A move on a path leaving through `break`, `continue`, or `return` no longer reaches
    the code that follows it — removing a class of false positives, in and out of loops.
  - Writing to a moved place makes it valid again rather than counting as a use of it, so
    `let moved = s; s = "again";` is accepted. Assigning a field works the same way; a
    write whose *base* is gone is still an error.
  - A dereference is a place: `*p` and `(*p).f` can be named, and moving the same value
    out of a reference twice is caught rather than ignored.
  - Generic function bodies, generic impl methods, and named let-polymorphic closures are
    analysed rather than skipped. Bodies that still cannot be analysed produce a warning
    naming the reason instead of failing silently.
  - A by-value `self` method is rejected when called through a reference, and a
    `&var self` method is rejected through a shared reference, in every receiver form. A
    reference grants access, never ownership. `&self` methods and owned receivers are
    unaffected, as is a `Copy` pointee.
  - Consuming a non-`Copy` element out of a borrowed `T[]` is rejected.

- **Known limitation: closures are not tracked as owners.** Every function type is treated
  as `Copy`, so a closure that captures a non-`Copy` value can be reused freely, and
  calling one never consumes what it captured:

  ```metel
  fun call(f: () -> String) -> String { f() }

  let s = "hello";
  let f = () -> String { s };   // captures a non-Copy value
  let a = call(f);
  let b = call(f);              // accepted, though `f` is once-callable
  ```

  Treat `--move-check` in this release as checking ownership of *values*, not of closures.
  This is a checker gap, not memory unsafety — the runtime deep-clones a closure's
  environment at creation, so both calls produce a value. It is the reason move checking
  is not yet the default.

- **The `Drop` aspect is declared, but destructors do not run in this release**, and
  **writing a `drop` body is therefore rejected** rather than compiling into a destructor
  that never fires:

  ```metel
  extend Handle: Drop {
      fun drop(self) { close(self.fd); }   // rejected: this cleanup would never happen
  }

  extend Handle: Drop {
      fun drop(self) {}                    // fine — declares Drop, promises nothing
  }
  ```

  Declaring a type `Drop` still works and everything it means at the type level is
  available: the `Copy`/`Drop` exclusion, the eligibility rules, `T: Drop` and `T: !Drop`
  bounds, the ban on `Drop` for anonymous records, and the refusal to partially move a
  `Drop` value. Only invocation is missing. If you have cleanup to run today, put it in an
  ordinary method and call it. This applies to `std::core::Drop` specifically — a module's
  own unrelated `Drop` aspect is unaffected.

- **`extend` on a concrete structural target is now a diagnostic rather than an internal
  error.** `extend i64[]: Area { … }`, `extend (i64, i64): Area { … }` and
  `extend { w: i64 }: Area { … }` report the target kind and the form that works:

  ```
  cannot `extend` a tuple type without type parameters: only the generic form is
  implemented, so this block's methods could never be found. Write it as
  `extend<A, B> (A, B): Aspect { … }`, or use a named struct
  ```

  A tuple or record target in the *generic* form is rejected too — it typechecked and then
  was invisible to both dispatch and bound satisfaction. Of the structural targets, the
  generic **array** form is the one that works: `extend<T> T[]: Display { … }` registers
  and dispatches as before.

- Auto-deref now reaches through a reference in two places it previously missed: an array
  intrinsic resolves through `&T[]` and `&[T; N]` (`arr.len()` where `arr: &i64[]` needed
  `(*arr).len()` before), and an aspect method resolves through `&T` under a `T: Aspect`
  bound, so a read-only generic can borrow its parameter and still call methods on it.

- `impl Aspect` is now lowered wherever it appears in a parameter annotation, not only as
  the annotation's outermost type. `impl Printable[]` previously bound the *array* type
  rather than its element, making the bound vacuous. Nested occurrences in generic
  arguments, tuples, records, references, function types, and associated-type projections
  are lowered too.

**Arrays:**
- **`T[]` is now a non-owning, immutable, unconditionally-`Copy` borrowed view.** Produced
  only by borrowing a `List<T>`, a `[T; N]`, or another slice; array literals with no
  expected type now default to `[T; N]`. The existing `[T; N]` → `T[]` coercion means most
  code needs no change — it only differs at a genuinely unannotated literal.
- `List<T>` gains `.set(i, value) -> Perhaps<T>`, overwriting in place and returning the
  replaced value, or `None` if out of bounds.

**References:**
- **`&<rvalue>` and `&var <rvalue>` no longer require binding the value to a name first**
  (`foo(&Vec::new())`, `foo(&var Vec::new())`). A literal, call result, or construction is
  materialized into a fresh, independent cell and referenced directly. Nothing outside the
  expression can alias that cell, so a mutable reference to it is always sound.

**Breaking changes:**
- **Field initializers use `=`, not `:`** — `Point { x = 1.0, y = 2.0 }`. This completes
  the rule that `:` classifies and `=` defines. Field *declarations* (`message: String`),
  enum variant declarations, and patterns are unchanged and still use `:`.

  Migration is mechanical but **must not be done with a regex.** Declarations, patterns
  and literals share brace syntax and co-occur on one line — `Perhaps::Some { value } =>
  Perhaps::Some { value = f(value) }` has a pattern and a literal in one expression, and
  only the literal changes. Rewrite over parsed field-initializer spans.
- **`a[0] = 9` through a `T[]` no longer compiles.** Mutate via `List<T>` or `[T; N]`.
- **`record` is now a keyword** and can no longer be used as an identifier.
- **`String` and `List<T>` read-only methods now take `&self` instead of `self`** —
  `String`'s entire method surface, and `List<T>`'s `get`/`len`/`as_slice`/`map`/`filter`/
  `fold`/`find`/`concat`. Only observable under `--move-check`, where calling two such
  methods on one binding previously moved it on the first call.

**Diagnostics:**
- New error code [T0019](../reference/error-codes.md#t0019--use-of-moved-value), reported
  only under `--move-check`, with distinct wording per rule rather than one generic
  message: use after move, a partially moved value used as a whole, a partial move of a
  `Drop` type, a banned array-element move, a `&var` moved by a use that is not a reborrow,
  and a move out of a reference. Each names the binding and the location of the move.
- Taking a `&var` reference through a shared reference reports `T0006` in every lvalue
  form — `&var r.field` as well as `&var *r` — where one form previously reported a
  non-exhaustive-match code.
- A malformed record projection is diagnosed directly, instead of against a synthesised
  type name that appears nowhere in the program.
- A generic field type in a `Copy` eligibility error is rendered as written — `Inner<T>` —
  rather than leaking the inference variable behind it (`Inner<?t16>`).

**Fixes:**
- Undeclared type and aspect names in annotations and bounds are rejected at their
  declaration, including unused function signatures, unused struct/enum fields, and
  `extend` clauses. Diagnostics name the unresolved type or aspect instead of blaming a
  later unification failure.
- A record no longer satisfies an aspect bound vacuously; it must actually meet it.
- `..` on a negative row bound is rejected, since "at least these fields, negated" has no
  coherent reading.
- `Copy` eligibility now sees conditional impls on generic field types, so
  `extend<T: Copy> Outer<T>: Copy` is accepted when `Outer`'s field is an `Inner<T>` that
  is itself conditionally `Copy`.
- `return`, `break`, and `continue` nested inside an ordinary expression position no longer
  crash the interpreter. `1 + (return 7)`, `f(return 7)`, `[return 7, 1]`, a struct-literal
  field, a `match` scrutinee, an `if` condition and a `let` initializer each aborted the
  process; the signal now propagates to the construct that owns it.
- Taking a reference to a field reached **through** a reference now works. Both `&r.a` and
  `&(*r).a`, and the tuple, array, nested, and `&var` equivalents, previously raised an
  internal error. Reading such a field always worked — only taking a reference to one did
  not.
- `Clone` exists as an aspect but has essentially no standard-library impls, so `T: Clone`
  is not yet usable as a bound for a primitive or `String`.

## v0.11.0

**Released 2026-07-24.** The spec's `Since v0.11.0` / `Changed in v0.11.0` markers
refer to this entry.

**Enum variants:**
- A match arm may name a variant without its `Enum::` prefix when the scrutinee's
  enum determines it: `match c { Red => .., Green => .. }`. Resolution is
  type-directed against the scrutinee's own type — not a lexical import — so two
  enums may both declare `Red` with no ambiguity.
- The same applies in expression position, against the *expected* type:
  `let c: Colour = Red;`, `paint(Blue)`, `fun favourite() -> Colour { Green }`.
- **`None`, `Some`, `Ok` and `Err` are ordinary variants, not literals.** They have
  no special status in the grammar or the type system and resolve exactly as a
  user-declared variant does. Qualified forms remain valid everywhere.
- A bare variant is a last resort: an in-scope binding wins, and so does a
  same-named unit struct. Where no expected type exists the bare form does not
  resolve — there is deliberately no search for "some enum, somewhere".

**References:**
- Explicit `*expr` returns, for reading through a reference and, as an assignment
  target, for writing through a `&var T`. This reverses v0.10.0's removal of
  explicit dereference syntax.
- Auto-deref is now confined to *selectors* — field access, field assignment,
  indexing, and method dispatch. Call arguments and operator operands are spelled
  explicitly: `add(*p, *q)`, `*p + *q`.
- Matching a `&T`/`&var T` scrutinee matches against the referent's own patterns.
- `&*p` is a reborrow that shares the referent's storage; reborrowing a `&var T`
  as `&T` downgrades to shared.
- Index-path write-through works through a reference: `xs[0] = 9` for
  `xs: &var i64[]`.
- Tuple elements are assignable — `t.0 = v`, `t.0 += v`, and nested and chained
  forms — including through a `&var` reference.

**Breaking changes:**
- **Assignment to a reference-typed binding now rebinds it**, like every other
  type. `*p = v` is the spelling that writes through. Previously a bare `p = v`
  wrote through the reference, which made repointing a `&var T` unrepresentable.
  Migration is mechanical: `p = v` becomes `*p = v`.
- **Write-through takes one `*` per reference layer.** The previous rule peeled
  every layer at once, so `pp = 5` on a `&var &var i64` wrote the innermost value;
  it is now `**pp = 5`. In exchange, `*pp = &var m` repoints the inner reference,
  which the old rule could not express.
- `&` applied to a field or element now **aliases** the original storage instead
  of snapshotting a copy, so later writes are visible through it. It remains
  read-only.

**Diagnostics:**
- `==` and `!=` on operand types the evaluator cannot compare — references,
  structs, enums, arrays, tuples, unit — are rejected at compile time
  ([T0005](../reference/error-codes.md#t0005--invalid-operand-types)) instead of
  aborting at run time with an internal error.
- A binary operator whose operands disagree now names the operator:
  ``operator `==` cannot be applied to an integer literal and `String` `` rather
  than a bare `cannot unify`.
- Address-of a non-addressable place — a literal, a call result, a struct or enum
  construction — is a compile-time error with a span, not a runtime internal
  error. The rule was always static-determinable.
- `&var *r` on a shared reference is a compile-time error rather than a runtime
  failure.
- Assigning to a tuple element out of range, or through an immutable binding,
  reports a type error instead of an internal error.

**Fixes:**
- A closure with no declared return type is no longer typed `()` at the call site.
  Pass 1 inferred it correctly and pass 2 discarded it; `let f = () -> { 42 };
  let n = f(); n + 1` failed.
- Type-directed read-copy decides whether to peel against the *substituted* type,
  so `let n: i64 = g();` works for `fun g() -> &i64` — previously only the
  syntactically-a-reference forms did, and a call returning `&T` did not.
- Generic bodies constructed at call time use the argument and receiver types
  recorded at the call site, refined over the runtime-derived ones. An empty
  collection has no element to sample, and the resulting `Never` coerced without
  ever pinning a type parameter, so `[].eq(&[])` failed with an error pointing
  inside `std::core`.
- A bare variant that can never resolve is reported rather than silently accepted.

**Dispatch and bounds:**
- **Two aspects may register a same-named method against the same generic or structural
  target** — `T[]`, `Wrapper<T>` — without silently aliasing. The single-slot registries
  previously kept whichever impl was registered last, regardless of which one's bounds the
  concrete instantiation actually satisfied, so calls could dispatch to the wrong impl.
  Affects nominal generic structs identically, not only arrays.
- **A generic struct or array implementing `Iterable<T>` generically** — `extend<T>
  Wrapper<T>: Iterable<T>`, rather than a concrete `extend Counter: Iterable<i64>` — now
  derives its `for`-in element type correctly. Two separate paths were wrong: inference read
  the registry's recorded type arguments, which for a still-generic impl are the impl's own
  parameter *names* rather than types, and construction searched only the concrete method
  environment, never the polymorphic one.
- **An associated type's declared bound is registered on its projection.** An aspect may
  write `type Item: Display;`, but the placeholder minted for `Self::Item` never carried
  that bound, so chaining directly onto a projection result — `c.get().to_string()` — failed with
  a spurious "cannot infer receiver type" (T0002).

## v0.10.0

**Released 2026-07-17.**

**Language surface:**
- `public`, `var`, and `extend` are now the canonical spellings. The old
  `pub`, `mut`, and `impl` declaration spellings are removed.
- Empty aspect declarations may be written as `aspect Name;`.
- Bodyless positive and negative aspect implementations are accepted:
  `extend Type: Aspect;` and `extend Type: !Aspect;`.
- Zero-field structs and zero-field enum variants may be constructed with or
  without braces: `Empty` / `Empty {}` and `Flag::On` / `Flag::On {}`.
- `return`, `break`, and `continue` are expressions of type `!`, so they work
  in braceless `if` arms, match arms, loop tails, and other expression positions.

**References and control flow:**
- Reference types are now spelled `&T` and `&var T`.
- Explicit dereference syntax is gone; field access, method calls, function
  calls through references, type-directed reads, and write-through assignment
  handle ordinary reference use.
- Reference operations chain through multiple layers such as `&&T` and
  `&&var T`.
- The bottom type `!` is user-writable, coerces to any type, participates in
  exhaustiveness for uninhabited enum variants, and is checked for `-> !`
  functions.

**Aspect and type system:**
- Conditional aspect implementations are enforced, including `where` clauses
  and negative bounds.
- Aspect implementation coherence is enforced with orphan-rule and overlap
  checks.
- Negative bounds (`T: !Aspect`) and negative implementations
  (`extend Type: !Aspect;`) participate in bound checking and coherence.
- Associated types are supported in aspects and implementations, including
  projections such as `T::AssocType` and equality-constrained bounds.
- Return-position `impl Aspect` is supported as an opaque static return type.
- Structural aspect implementations over built-in constructors such as arrays
  participate in aspect-bound satisfaction.
- Bare-parameter blanket implementations such as `extend<T> T: Aspect` are
  allowed only when the aspect is local to the declaring module.
- Coherence's disjoint-negation overlap check now recognizes structural
  targets (arrays, tuples, function types) the same way it already did for
  named types: two conditional implementations for the same structural
  target, distinguished only by a positive versus negative bound on the same
  type parameter, no longer incorrectly conflict.

**Standard library:**
- `Perhaps` and `Result` gain `.yolo()`.
- `Perhaps` gains `.ok_or(error)`.
- `Result` gains `.map_err(f)` and `.ok()`.

**Breaking changes:**
- Replace `pub` with `public`.
- Replace `mut` bindings with `var` bindings.
- Replace `impl` blocks with `extend` blocks.
- Replace `*T` / `*mut T` with `&T` / `&var T`.
- Remove explicit `*p` dereference syntax.

**Fixes and cleanup:**
- Generic method bodies now recover the receiver's own type parameters when
  reconstructing method dispatch.
- Zero-argument generic calls can use the caller's expected type when arguments
  alone do not determine all type parameters.
- Aspect dispatch, import resolution, and the runtime type registry now use
  stable symbol identities, avoiding same-name collisions across modules.
- Generic bounds are preserved when a type variable is aliased to another
  type variable during inference, instead of being silently dropped.
- The RFC/process documentation was reorganized around the current public docs
  and implementation state.

## v0.9.1

Bug fixes.

**Fixes:**
- `print` and `println` now print any value whose type implements `Display`, dispatching the user's `to_string` — previously a struct or enum with a `Display` implementation typechecked but panicked at runtime, and had to be printed via an explicit `.to_string()`
- A tuple type now accepts an array suffix: `(T, U)[]` parses and typechecks in return, parameter, local-annotation, and struct-field positions (and a tuple is accepted as a generic type argument, e.g. `List<(String, String)>`)

**Testing and tooling:**
- The integration harness now runs evaluator and typechecking fixtures through the same full module pipeline as the shipped binary, eliminating the old single-program shortcut that drifted from real `std::core` behavior

## v0.9.0

The first presentable standard library.

**Language:**
- Methods on generic types now work end-to-end. Generic structs *and* generic enums can carry methods with their own type parameters (`fun map<U>(self, f: (T) -> U) -> Box<U>`), closures, and `match self`, and they dispatch correctly across module boundaries. This unblocks the standard library's methods on `Perhaps`, `Result`, and `List`

**Standard library — `std::core` (auto-imported):**
- `Perhaps<T>` combinators: `is_some`, `is_none`, `map`, `and_then`, `unwrap_or`, `unwrap_or_else`
- `Result<T, E>` combinators: `is_ok`, `is_err`, `map`, `and_then`, `unwrap_or`, `unwrap_or_else`
- `List<T>` ergonomics: `map`, `filter`, `fold`, `find`, `concat` (in addition to `new`/`from`/`push`/`pop`/`len`/`get`/`as_slice`)
- `String` utilities: `is_empty`, `to_upper`, `to_lower`, `trim`, `trim_start`, `trim_end`, `contains`, `starts_with`, `ends_with`, `index_of`, `split`, `replace`, `repeat`, `chars`, `char_at`, `substring`, and the associated `String::join`. Index-based operations count Unicode scalars and are total (out-of-range clamps or returns `None`)
- `OsError` — the error type for the host modules, with a `Display` implementation and a `message()` accessor

**Standard library — host modules (explicit import):**
- `std::env` — `get(name) -> Perhaps<String>`, `vars() -> EnvVar[]` (read-only)
- `std::fs` — text-oriented file operations (`read_to_string`, `write_string`, `append_string`, `exists`, `read_dir`, `create_dir`, `create_dir_all`, `remove_file`, `remove_dir`, `remove_dir_all`), all returning `Result<_, OsError>`
- `std::process` — `args()` and shell-free synchronous `run(command, args) -> Result<ProcessOutput, OsError>`

**Known gaps (tracked):**
- `std::math` and the comparison-dependent `List` methods (`sort`, `contains`) await a forthcoming `Ord`/`Eq` aspect

(The `print`/`println` Display limitation and the tuple array-suffix parse gap noted here at release were fixed in v0.9.1.)

## v0.8.3

Standard library expansion and module system clarifications.

**New language features:**
- Function overloading — a module may declare multiple free functions with the same name, distinguished by parameter types. Resolution is exact-match only: argument types must equal a candidate's parameter types exactly, with no implicit numeric coercion participating in selection (bare numeric literals default before selection, so `f(42)` picks an `i64` overload). Overloaded functions must be non-generic with every parameter annotated; calls with no matching candidate list all available signatures in the error
- Aspects can now be implemented for primitive types — `extend i64: Display { … }` and the like typecheck and run; the standard library's `Display` and `From` implementations for the primitives are declared this way
- `native` declaration syntax for stdlib-only host-backed implementations — free functions, methods, and aspect methods can be marked `native` with an explicit binding key. Reserved for the standard library; using it in user code is a compile error

**Standard library (breaking):**
- `print`/`println` now require `Display` at compile time — passing a type with no `Display` implementation is a type error (`T0012`) instead of a runtime panic
- A module's function overloads extend, rather than replace, a same-named standard-library function: if no overload matches exactly, the call falls back to the outer binding (e.g. overloading `print` for specific types keeps the generic `print` reachable for everything else)
- `assert` is now overloaded: `assert(cond)` and `assert(cond, msg)`. The separate `assert_msg` function is removed — replace `assert_msg(c, m)` with `assert(c, m)`
- `string_len(s)` is removed in favour of a `len` method on `String`: use `s.len()`
- `string_concat(a, b)` is removed — use the `+` operator: `a + b`

**Module system:**
- Using `std` as a top-level module name is now a compile error. A file at `std.mtl` or anywhere under `std/` in the project tree produces: `error: module path std::… is reserved for the standard library`. The `std` keyword was already reserved in the language syntax; the interpreter now enforces the same reservation at the module path level.

**Internal improvements:**
- `std::core` is now a real module compiled into the interpreter binary and checked through the normal module pipeline, rather than a set of hand-registered builtins — the entire core surface (`Perhaps`, `Result`, `Display`/`From`/`Iterable`, `List<T>`, `print`/`println`/`assert`/…) is declared in standard library source. No user-visible behaviour change; `import std::core::…` works as before
- Overloaded calls dispatch by stable symbol identity rather than by name throughout the pipeline
- Symbol definition index — every declared symbol now has a stable definition site recorded during name resolution; used by diagnostics and future tooling
- Error span accessor — all error variants that carry source location now expose it through a uniform interface

## v0.8.2

Generic function recursion and forward-reference fix.

**Bug fixes:**
- Generic self-recursion now type-checks correctly; a generic function can refer to itself inside its own body without triggering `T0003 undefined name`
- Generic forward references now work the same way as monomorphic forward references; a generic function can call a later generic function declared in the same scope
- Mutual recursion across generic functions now type-checks and evaluates correctly; the pre-inference hoist pass now registers generic function schemes before any body is inferred

**Performance improvements:**
- **Incremental constraint solving** — `InferContext::solve()` now caches the solved substitution for the append-only prefix of the constraint list instead of re-solving the full set on every eager partial solve. This removes the dominant `0.8.2` baseline bottleneck in generic-heavy programs
- **Typechecker sub-phase profiling** — the benchmark harness now reports registry, inference, solve, scheme-environment, construction, and finalize timings so optimization work can target the real hot paths rather than evaluator guesses
- **Benchmark/profiling workflow** — `metel-bench` now benchmarks evaluator integration fixtures through the same parse → typecheck → evaluate path used by the test suite and emits machine-readable summaries plus call-graph artifacts
- **Measured impact on the release benchmark suite** — representative total runtime improvements from the original `0.8.2` baseline:
  - `int_04_generic_algorithms.mtl`: `1662.887 ms` → `160.724 ms`
  - `int_01_statistics.mtl`: `675.241 ms` → `87.376 ms`
  - `int_03_generic_option_chain.mtl`: `431.502 ms` → `76.467 ms`
  - `int_05_generic_data_pipeline.mtl`: `357.644 ms` → `66.298 ms`
  - `int_11_generic_sized.mtl`: `157.804 ms` → `27.107 ms`

**Internal improvements:**
- `hoist_fun_decls` now pre-registers generic function schemes and their aspect bounds, so generic visibility follows the same pre-pass architecture as monomorphic recursion instead of relying on per-function provisional bindings
- Regression coverage added for generic self-recursion and generic mutual recursion in both the typechecking and evaluator integration suites

## v0.8.1

Post-inference elaboration pipeline. No new language surface.

**Internal (interpreter architecture):**
- **Elaboration pass** — a dedicated `elaborator` stage runs between the typechecker and evaluator and resolves every `MethodDispatch` call site to `Inherent` or `Aspect { aspect_id }` before evaluation begins. The evaluator now accepts `ElaboratedModuleGraph` (a newtype proof that elaboration has run) instead of `TypedModuleGraph` directly.
- **SymbolId infrastructure** — every top-level declaration is assigned a stable `SymbolId` by the name resolver at declaration site, and every import binding carries the same `SymbolId`. Builtin types and aspects have reserved IDs (1–99); user-defined symbols start at 1000.
- **SymbolId-keyed aspect dispatch** — `RuntimeAspectImpl` carries `aspect_id: Option<SymbolId>` alongside its string name. `RuntimeRegistry::get_aspect_method_by_id` matches on `aspect_id` first, eliminating cross-module name collisions where two unrelated aspects share a method name.
- **Ambiguous same-type aspect methods rejected** — if two distinct aspects define the same method name on the same receiver type, elaboration now rejects the call with `T0013` instead of silently picking one impl by traversal order.
- **Environment documentation** — `TypeDefinitionRegistry` is annotated with its elaboration interface; `ElaboratedModuleGraph` carries a responsibilities table; `architecture.md`, `typechecker.md`, and `evaluator.md` are updated to reflect the new stage.
- **Regression suite** — four new full-pipeline fixtures cover: polymorphic calls across modules, cross-module aspect dispatch, two aspects with the same method name on different receiver types, and inherent/aspect method coexistence.

## v0.8.0

Sized numeric types, Char, List\<T\>, fixed-size arrays, turbofish, and fat-pointer `&var`.

**New language features:**
- **Sized numeric types** — `i8`, `i16`, `i32`, `i64`, `u8`, `u16`, `u32`, `u64`, `f32`, `f64`. Sized literal suffixes: `42i32`, `3.14f32`, `255u8`. All casts between sized types are explicit (`as`). Array indices must be `u64`.
- **Polymorphic numeric literals** — unsuffixed integer and float literals unify with whatever numeric type the context demands (let annotation, function parameter, struct field, return type, or the other operand in a binary expression). Without context they default to `i64` / `f64`. `mut` reassignment (`m = 99` where `m: i32`) also propagates the declared type to the literal. Negative minimum literals (`-128i8`, `-32768i16`, `-2147483648i32`) are accepted at the lexer level.
- **Cross-sized numeric `From` impls** — all 90 pairwise casts among the 10 numeric types are supported via `as` (`i8 as u32`, `f32 as i64`, etc.). Previously only `i64 ↔ f64` was supported.
- **`Char` type** — Unicode scalar value; single-quoted literals (`'a'`, `'\u{1F600}'`); `u32::from(c)` and `Char::from(n)` conversions; implements `Display`
- **`List<T>`** — standard growable-sequence type in `std::core`; replaces ad-hoc `array_push` usage; methods: `new`, `from`, `push`, `pop`, `len`, `get`, `as_slice`
- **Fixed-size array type `[T; N]`** — compile-time-known length; repeat construction `[v; N]`; coerces to `T[]`; `.len()` method; array patterns on `[T; N]`
- **Turbofish** — explicit type arguments at call sites: `f::<T>(args)`, `zip::<A, B>(as, bs)`
- **`&var` for lvalue paths** — `&var obj.field`, `&var arr[i]`, and chains thereof produce a `*mut T` that writes back to the original storage location

**Bug fixes:**
- Generic functions with multiple independent type parameters (e.g. `fold_left<T, A>`) no longer have their type parameters collapsed when a module-level constraint solve follows a single-parameter generic function
- Same-tier glob import conflicts (`import a::*` and `import b::*` both exporting the same name) no longer raise an error at import resolution; the error fires at the first use site of the ambiguous name
- `&var x` on a non-`var` binding is now a type error (T0006); previously accepted silently, allowing immutable bindings to be mutated through a pointer
- Field assignment (`p.field = v`) on a non-`var` binding is now a type error (T0006); previously the field mutability check was missing, allowing struct fields to be mutated through an immutable binding

**Breaking changes:**
- `array_push` and `array_len` are removed as top-level built-in functions; use `List<T>` for mutation and `.len()` on arrays and lists
- Code that previously relied on `&var x` or `p.field = v` with a non-`var` binding will now fail typechecking

## v0.7.0

Language quality, pointer semantics, closure stabilisation, and aspect bounds.

**Breaking changes:**
- Anonymous closure expressions now use `(...) -> ... { ... }`; `fun(...)` is no longer accepted in expression position, and function types are written as `(T) -> U`
- Struct fields are module-private by default; cross-module field access and construction now require `pub` on each exposed field
- Mutable bindings now use `var`; standalone `var x = value;` is no longer accepted, and `for` / `for-in` bindings use the same `var` form

**New language features:**
- **Explicit receiver semantics** — methods may declare `&self` (shared read) or `&var self` (shared mutable) receivers; `&var self` mutations are visible to the caller without a writeback convention
- **Regular and mutable pointer types** — `&expr` and `&var expr` produce `Pointer<T>` and `MutPointer<T>` values; assignment through `*ptr` and function-pointer auto-deref are supported
- **Aspect bounds on generic type parameters** — functions, structs, and enums may now declare aspect bounds on their type parameters; bounds are enforced by the typechecker and violation is error `T0012`:
  - Inline single bound: `fun foo<T: Comparable>(x: T)`, `struct SortedList<T: Comparable>`
  - Inline multi-bound with `+`: `fun foo<T: Comparable + Printable>(x: T)`
  - `where` clause: `fun foo<T>(x: T) where T: Comparable + Printable`
  - `impl Aspect` anonymous parameters: `fun foo(x: impl Display)`
  - Aspect methods declared by a bound are available on the type parameter inside the function body
  - `T0012` is emitted at the call/construction site with span on the offending argument
- **String interpolation** (`${expr}`) — string literals may contain `${…}` placeholders; each hole desugars to `.to_string()` concatenated with surrounding fragments via `+`
- **String concatenation** — `String + String -> String`
- **Aspect default methods** — an aspect method may provide a default body; `impl` blocks may omit defaulted methods and inherit them automatically
- **`Self` in impl signatures** — `Self` may be used as a parameter or return type in `impl` method signatures
- **Match arm blocks** — match arm bodies may be a block in addition to a bare expression

**Bug fixes:**
- Computed index assignment (`arr[i + 1] = v`, `s.data[offset * 2] = v`) now works correctly; previously any computed index expression caused an internal error
- `&var self` methods on nested struct fields now mutate in place
- `impl` methods with `T`-typed parameters on generic structs now resolve correctly in Pass 2
- Bounded type parameter method dispatch correctly enforces arity and argument types
- `?` (error propagation) — routed through `From`-based coercion; typechecker emits T0007 when no `From` impl exists
- Generic functions returning an ascribed `None : Perhaps<T>` now correctly constrain the inferred return type

**Tooling:**
- CLI version is derived from `CARGO_PKG_VERSION` rather than a hardcoded string
- Source file extension corrected to `.mtl` throughout public docs
- `mod` and `use` removed from the reserved keyword list

**Spec clarifications:**
- `pub` is not valid on top-level `let` or `mut` bindings

## v0.6.4

Module system technical debt.

**Internal improvements:**
- `TypeDefinitionRegistry` is now used as the cross-module type accumulator in `check_graph`, replacing the `Vec<Decl>` approach that cloned raw AST nodes; cross-module struct field type references now resolve correctly even when the field type comes from an indirect dependency
- `InferContext::new` accepts `imported_schemes` directly, enforcing the dual-registration invariant (inference + construction passes both see imported names) at the type level
- `declared_names` map added to `ResolvedNames` during name resolution, replacing an O(n) AST scan in `build_import_schemes` for T0009/T0003 distinction
- `resolve_path_root` extracted to `src/module_paths.rs` as a single shared implementation for both `module_loader` and `name_resolver`; fixed a regression where the `Name` path root incorrectly doubled the module name segment
- `StdPrelude::schemes()` / evaluator builtin parity assertion added as a compile-time-checked test

**Compatibility:**
- No language-visible changes.

## v0.6.3

Module system — feature complete.

**Bug fixes:**
- `return` and `break` are now valid as bare match arm bodies without enclosing braces: `arm => return value`
- Diamond module dependencies (same physical file reachable via two different logical paths) no longer fail with T0003; the name resolver now dereferences path aliases to their canonical form

**Internal improvements:**
- `?` operator desugared in a pre-pass (`path_normalizer::desugar_propagate_error`) rather than carried through inference and construction; `Expr::PropagateError` no longer exists after normalization
- `Type::Perhaps` and `Type::Result` convenience variants removed from the `Type` enum; both types are now represented uniformly as `Type::Named("Perhaps", ...)` and `Type::Named("Result", ...)`
- Per-module isolated runtime environments validated with cross-module closure-capture and mutual-recursion tests
- All aspect method dispatch key construction routed through `ImplMethodKey::to_env_key()`, eliminating ad-hoc format strings in the evaluator

**Compatibility:**
- No language-visible changes except the match arm body fix, which is purely additive.

## v0.6.2

Evaluator normalization.

**Internal improvements:**
- `Value::Perhaps` and `Value::Result` dedicated variants removed; all `Perhaps` and `Result` values now use the general `Value::Enum { name, variant, fields }` representation, eliminating special-case dispatch throughout the evaluator
- `evaluate_graph` now initialises each module in its own isolated `Environment` seeded with builtins and cross-linked via the `imported_names` table populated by `check_graph`; replaces the flat-merge strategy from v0.5.0

**Compatibility:**
- No language-visible changes. All existing programs produce identical output.

## v0.6.1

Type system cleanup and `std::core` virtual module.

**Internal improvements:**
- Unified `TypeDefinitionRegistry` replaces four separate flat maps (`struct_env`, `method_env`, `enum_env`, aspect impls) in the type inference and construction passes; a single registry instance is now the source of truth for all type and impl data
- `ImplMethodKey` enum replaces flat string concatenation for impl method dispatch keys in the evaluator
- `StdPrelude::default()` is the single source of truth for all built-in function schemes, eliminating the previous divergence between the inference and construction registries

**New language features:**
- `std::core` virtual module: `Perhaps`, `Result`, `Display`, `Iterable`, `From`, and all built-in functions are available in every module without any explicit import
- Glob import tiers: the runtime auto-imports `std::core` at `Std` tier (lowest priority); user `import path::*` declarations use `User` tier and silently win over `Std` tier without a conflict error

**Compatibility:**
- All existing programs are unaffected; `std::core` names that were previously available globally continue to work without import statements

## v0.6.0

Module semantics.

**Enforced module semantics (previously deferred from v0.5.0):**
- Visibility enforcement: `pub` is required for a declaration to be importable; private items produce a compile-time error (T0009) when referenced from another module
- Import scoping: only names brought in scope by `import` are accessible; accessing an undeclared name is a compile-time error (T0003)
- Alias resolution: `import mod::name as alias` makes `alias` callable and removes `name` from scope
- Import conflict detection: two imports binding the same local name produce a compile-time error (T0011); explicit imports silently win over conflicting glob imports
- Glob visibility filtering: `import mod::*` now includes only `pub` items from the source module; private items are excluded
- Re-export propagation: names re-exported via `export` are part of the facade module's public API and importable by consumers without importing the underlying module directly
- `pub` declarations require complete type annotations (T0010): every parameter and the return type must be annotated on a `pub fun`

**Internal improvements:**
- Name resolver wired into the type-checking pipeline (`load_root → resolve → normalize → check_graph → evaluate_graph`)
- Flat-merge compatibility shim and last-segment fallback removed
- `root::`, `self::`, and `super::` path roots now compute correct module paths in both the loader and name resolver

**Compatibility:**
- Single-file programs and programs using only `pub` items across module boundaries are unaffected
- Programs that imported private items or relied on global declaration visibility will need `pub` annotations added

## v0.5.0

Module system.

**New language features:**
- Multi-file programs: each `.mtl` file is a module; the module graph is built from `import` declarations
- `import path::Name;` both loads the referenced file and brings `Name` into scope
- Import forms: single name, alias (`as`), group (`{A, B}`), glob (`*`), module handle
- `export path::Name;` re-exports a name from a submodule into the current module's public API
- `pub` on `fun`, `struct`, `enum`, and `aspect` marks declarations as externally accessible
- Absolute and relative path roots: `root::`, `std::`, `self::`, `super::`
- Fully-qualified paths valid in type and expression position without a preceding `import`
- Circular imports detected at load time with a full chain in the error message
- Facade modules: `parser.mtl` alongside `parser/` directory — no special `mod.mtl` file
- File-to-module mapping via `::` → `/` with no special cases

**Shipped in v0.6.1:**
- `std::core` auto-import and standard library core types

**Compatibility:**
- Single-file programs with no `import` or `export` declarations remain valid without modification

## v0.4.2

Evaluator refactor, test restructure, and keyword cleanup.

**Breaking changes:**
- `Perhaps::Nope` renamed to `Perhaps::None`; the standalone `nope` keyword is now `None`

## v0.4.1

Technical debt, bug fixes, and internal cleanup.

**Bug fixes:**
- `TypeErrorCode::T0005` ("Invalid operand types") is now emitted for arithmetic operators (`+`, `-`, `*`, `/`, `%`) applied to non-numeric types (e.g. `true + false` is now a type error)
- Unary negation (`-`) on non-numeric types is now a type error
- Ordering comparisons (`<`, `<=`, `>`, `>=`) on non-comparable types (non-numeric, non-String) are now type errors
- `Pattern::Nope` latent bug eliminated — `nope` values are now exclusively `Value::Perhaps(None)`, so the pattern can no longer silently miss the `Value::Enum { name: "Perhaps", variant: "Nope" }` form

**Internal improvements:**
- `Value::YoloResult` renamed to `Value::Result`; `Perhaps` and `Result` values are now first-class runtime variants — no longer stored as `Value::Enum`
- Large enum variants boxed in `Decl`, `Stmt`, `TypedDecl`, `TypedStmt` (stack frame sizes reduced from 896–1040 bytes to 8 bytes)
- Dead utility methods removed (`Program::new`, `Type::is_numeric`, `Type::is_unit`); reserved fields annotated with `#[allow(dead_code)]`
- All clippy style/idiom warnings resolved

## v0.4.0

Aspects and upgraded builtins.

**New language features:**
- Aspect declarations — `aspect Foo { fun method(self) -> T; }`
- `extend Type: Aspect` blocks with method dispatch via `.method()` syntax
- `Iterable<T>` aspect — user-defined types usable in `for-in` loops
- `From<S>` aspect — `as` cast desugars to `T::from(value)`; user-defined casts for any type pair
- `Display` aspect — `.to_string()` on `i64`, `f64`, `boolean`, `String`; `print`/`println` polymorphic via Display
- `?` operator now supports cross-type error coercion: if the function's error type `E2` implements `From<E1>`, `?` calls `E2::from(e)` automatically

**Builtin changes:**
- `print(v)` and `println(v)` are now polymorphic (`<T: Display>`) — accept any Display type
- `i64::from(f: f64)` and `f64::from(n: i64)` built-in From impls replace the hardcoded `as` special case
- Deprecated: `print_int`, `println_int`, `print_float`, `println_float`, `int_to_string`, `float_to_string`, `bool_to_string` (use `.to_string()` and polymorphic `print`/`println`)

**Bug fixes:**
- Keyword-prefix identifiers (`break_sum`, `return_value`, `let_x`) now parse correctly as identifiers
- Multiple `extend Y: From<X>` blocks with different source types now dispatch independently

## v0.3.0

Generics and type-inference improvements.

**New language features:**
- User-defined generic functions — `fun id<T>(x: T) -> T` — monomorphised at each call site
- User-defined generic structs — `struct Box<T> { value: T }`, `struct Pair<A, B> { ... }`
- User-defined generic enums — `enum Maybe<T> { Some { value: T }, None {} }`
- Let-polymorphism — unannotated `let`-bound closures are generalised to polymorphic schemes (`let id = fun(x) { x }` works at `i64`, `boolean`, and `String` in the same scope)
- Braceless `if` body — `if (c) expr` and `if (c) a else b`
- `struct` and `enum` declarations are allowed inside function bodies

**Type-inference improvements:**
- `expected_ty` propagates into match arm bodies — bare `[]` and `nope` resolve without ascription when the surrounding return type is known
- Callee parameter types propagate into argument construction — `find(words, nope)` resolves without ascription when the parameter type is `Perhaps<String>`
- Lvalue path assignment — `obj.field = val` and `arr[i] = val` work on non-bare receivers (e.g. `get_foo().bar = 1`)

## v0.2.0

Evaluator improvements, DX features, and language quality fixes.

**New language features:**
- Type ascription operator `:` — `[] : i64[]` guides type inference without runtime cost
- Shorthand struct field initialisation — `Point { x, y }` desugars to `Point { x: x, y: y }`
- Trailing commas allowed in function parameter lists and argument lists

**New built-in functions:**
- `assert(cond: boolean)` — panics with `"assertion failed"` if `cond` is `false`
- `assert_msg(cond: boolean, msg: String)` — panics with `msg` if `cond` is `false`
- `dbg<T>(v: T) -> T` — prints `[dbg] <value>` to stderr and returns the value unchanged
- `print_int(n: i64)`, `println_int(n: i64)` — print an `i64` without/with newline
- `print_float(f: f64)`, `println_float(f: f64)` — print a `f64` without/with newline

**Bug fixes:**
- Arrays now have value semantics — binding an array to a new variable produces an independent copy
- Error spans now report `file:line:col` instead of raw byte offsets
- Complex expressions (field access, calls) are now valid array index operands

**Developer experience:**
- Runtime panics now include a call-stack trace showing function name and call site

## v0.1.0

Initial language version. Implemented by the tree-walk interpreter.

**Features included:**
- Primitive types: `i64`, `f64`, `boolean`, `String`, `()`
- Variables: `let` (immutable), `mut` (mutable), lexical scoping, `fun`/type hoisting
- Functions: first-class values, closures with mutable capture, `?` operator (exact error type match only)
- Structs: literals, field access, methods (`impl`), `var self`, associated functions
- Enums: unit and struct-like variants, `impl` blocks
- Built-in generic types: `Perhaps<T>`, `Result<T, E>`, `Array<T>` / `T[]` (as special cases; user-defined generics are v0.3.0)
- Exhaustive pattern matching: all pattern kinds (see [Pattern Kinds](../reference/spec/expressions/patterns/index.md#pattern-kinds))
- Control flow: `if`/`else`, `while`, `for`, `for-in` (arrays and ranges only), `loop`, `break`/`continue`, `return`
- Type casting: `as` for `i64 ↔ f64`
- Never type (`!`)
- Tuples
- Built-in functions (see [Built-in Functions](../reference/spec/runtime.md#built-in-functions))

**Not included (v0.3.0+):**
- User-defined generic functions and types (see [Generics](../reference/spec/types/generics/index.md))
- User-defined aspects and `extend Type: Aspect` (see [Aspects](../reference/spec/declarations/aspects/index.md))
- `From`-based `?` coercion across different error types (see [The ? Operator](../reference/spec/functions/error-propagation.md))
- User-defined `Iterable<T>` implementations (see [For-In](../reference/spec/expressions/control-flow/for-loops.md#for-in))
