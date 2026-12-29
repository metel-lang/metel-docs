---
id: rfc-0311
title: "Compile-Time Values and Parameters"
date: '2026-12-28'
status: draft
bucket: core
tracking: 'https://github.com/metel-lang/metel-core/issues/726'
---

> **Builds on RFC-0312 (2026-12-29, language owner).** For the Storage contract stage the owner chose the minimum
> that makes `[T; N]` work: RFC-0312 (Compile-Time Length Parameters), `comptime N: u64` lengths, `Array<T, N>`
> declaring `Copy` and `Clone`, inference with today's turbofish. This RFC stays a draft for a later stage and widens
> RFC-0312: what it adds is what is left out there (other parameter types, `Structural` and derivable `Eq`, written
> parameters, `comptime let`, aspects with value parameters, array patterns against a parameter length). Two points
> remain open from the 2026-12-28 discussion: making "type-bearing" depend on signatures only, and conditional
> expressions in compile-time evaluation.

> **Status — draft (2026-12-28).** Requested by the language owner. It first carried only `comptime N: u64` lengths
> for metel-core#726 (Storage contract); the same day the owner widened it to compile-time values and parameters in
> general, with three decisions:
> - It takes RFC-0132 section 1 (`comptime let`, the comptime-known expressions, when a value is computed) and all of
>   section 3 (compile-time value parameters and the parameter position). `comptime fun` and `comptime if`
>   stay in RFC-0132 with their open questions.
> - *(Later the same day.)* **Labels and other types whose values exist only at compile time are not part of it.**
>   Label parameters (RFC-0132 section 3.6a to 3.6c) go to RFC-0175, which owns `Label`. The stage of such types,
>   what their values may reach, and the owner's decision that `comptime` on such a parameter is an error go to
>   RFC-0293, whose section 1 states them static by sort.
> - It adopts RFC-0293's stage and supply rule for value parameters (section 2.3). RFC-0293 keeps types, rows,
>   brands, origins, resolved parameters and the Core change.
> - A parameter may have any comparable data type (section 2.2), marked by the `Structural` aspect, which requires a
>   derived `Eq`; this RFC makes `Eq` derivable (section 2.2a).
>
> The text is restated against the spec as it stands: module-level constants are `let` declarations computed at
> compile time (RFC-0297), lengths are `u64`, and lookup on `[T; N]` goes through `[T]` (RFC-0124). The provisional
> decisions were settled by the owner the same day: a redundant `comptime` is an error (recorded for RFC-0293), user types opt in with
> `derives Structural`, which requires a derived `Eq`, kept open to becoming automatic (2.2), computed arguments in `< >` are parenthesized (2.4), and
> `[T; N]` is the lang item `Array<T, N>` (2.9).

> **Review round (2026-12-28): 4 high, 8 medium, 1 low; all addressed.**
> - **High:**
>   - A call could build a computed type the RFC excludes (`pad(n + 1, x)`). A parameter that appears in a type now
>     takes a closed value or a bare parameter (2.5).
>   - Being comptime-known is a property of an expression's inputs. The operations evaluated are the constants' (1.1),
>     which this RFC extends with field reads and built-in indexing.
>   - A rest pattern did not make a match exhaustive, and its binding had no type. A parameter-length array is now
>     matched as a `[T]` (2.6).
>   - `[T; N]: Copy` by `extend` conflicted with declaration-site `Copy`. `Array<T, N>` is now a compiler-owned lang
>     item declared with `derives Clone(T), Copy(T)` (2.9).
> - **Medium:** the evaluation schedule and instantiation limit (1.3); static-only values inside run-time types (1.4, later moved to RFC-0293 with labels);
>   eligibility checked at the declaration (2.2); canonical identity and privacy (2.2); determinacy for calls, types
>   and methods (2.3); aspects with value arguments (2.9); the sort-aware argument grammar (2.4); closures and function
>   items (2.8).
> - **Low:** the summary's call moved into `main`.

> **Confirmation round (2026-12-28).** Of the 13 findings, 7 were resolved and 6 partly; the remainders are fixed.
> - **New high, all fixed:**
>   - `Structural`'s grants go through the existing mechanisms: primitives derive it as opaque host types, tuples and
>     records have it field-wise, and the `derives` flow rules take it as a field-wise aspect (2.2).
>   - Array patterns match by length, with a bare `..` rest, borrowed rests anchored to the scrutinee, and consuming
>     by-value matches (2.6).
>   - An implementation's methods match the aspect's in stage and supply (2.9.2).
> - **Medium:**
>   - The stage is fixed at the declaration (2.1).
>   - `Deinit` is excluded by `requires !Deinit` (2.2).
>   - Lookup for rigid value parameters is conservative (2.9.1).
>   - The `array` and `structural` keys are registered (2.9.3).
>   - Parameter dependencies are tracked through bindings and forwarding calls (2.5.2).
>   - `Label` equality is an allowed operation (1.1); removed later with labels.
> - **Low:**
>   - The examples follow the determinacy rule.
>   - The summary type-checks.
>   - The `[T; 0]` index error is checked first.

## Summary

A **compile-time value** is one the compiler knows. Constants are compile-time values today (RFC-0297). This RFC
adds two more: a local `comptime let` binding, and a **compile-time parameter**, a parameter of a declaration whose
argument is a compile-time value, marked `comptime`. A parameter type is any type whose values can be compared
structurally, marked by the aspect `Structural`: integers, `boolean`, `char`, tuples, records and arrays of them, and
structs and enums that derive it. Types whose values exist only at compile time, such as RFC-0175's `Label`, are not
this RFC's.

A compile-time parameter is written by the caller among the arguments, or inferred in `< >` when argument types
determine it. The declaration is checked once, for every value, and instantiated once per distinct value. A `u64`
parameter is written bare as an array length.

```metel
fun reverse<T: Copy, comptime N: u64>(arr: [T; N]) -> [T; N] {   // N: inferred from `arr`
    var out := arr;
    var i: u64 := 0;
    while (i < N) { out[i] = arr[N - 1 - i]; i += 1; }
    out
}

fun pad<T: Copy>(comptime n: u64, fill: T) -> [T; n] { [fill; n] } // n: written, nothing determines it

enum Order derives Clone, Copy, Eq, Structural { Ascending, Descending }

fun sort(comptime order: Order, xs: &var [i64]) {                 // a written compile-time enum
    match (order) {                                               // a run-time match on a constant
        Order::Ascending => ..,
        Order::Descending => ..,
    }
}

struct Ring<T, comptime N: u64> { items: [Option<T>; N], head: u64 }

fun main() {
    let r: Ring<u8, 16> := Ring(items = [None; 16], head = 0);   // Option<u8> is Copy, so it repeats
    let p := pad(4, 0u8);                                          // [u8; 4]
    var v := [3, 1, 2];
    sort(Order::Ascending, &var v);
}
```

## Motivation

- **Fixed-size storage.** Without a length parameter a function over fixed arrays is written once per length or takes
  a slice and loses the length. std cannot declare `[T; N]`'s `Copy` and `Clone` (metel-core#1811; the compiler grants
  them by a named rule), `List::from_array` (deferred from RFC-0124), or a `Ring<T, N>`.
- **Compile-time configuration.** A mode, a flag or a small table chosen per instantiation, checked once and costing
  nothing at run time.
- **One rule.** RFC-0132 defined comptime values and `u64` lengths in two places with two admissible sets; RFC-0293
  then said where any parameter is written. This RFC states the value half once.

## 1. Compile-time values

### 1.1 What is known at compile time

Being known at compile time is a property of the values an expression reads, and evaluating it follows the rules for
constants.

1. **Inputs.** An expression is **comptime-known** when every name it reads is one of:
   - a constant, a module-level `let` (RFC-0297);
   - a `comptime let` binding in scope (section 1.2);
   - a compile-time parameter in scope (section 2), inside the declaration that has it; it is known though its value is
     fixed only per instantiation;
   - a named function used as a value, whose own type has no fields (RFC-0275 section 3).

   Literals read nothing. An ordinary `let` or `var`, and an ordinary
   parameter, are not comptime-known inputs even when their value could be computed: being comptime-known follows from
   how a binding is declared, not from constant propagation.
2. **Operations.** A comptime-known expression is evaluated by the dynamic semantics on values the compiler holds,
   with the operations a constant's initializer may perform
   ([constants.legality-3](../../reference/spec/declarations/variables/constants.md#spec.declarations.variables.constants.legality-3)),
   judged as for a constant: an operation that is evaluated and not allowed is `T0055`, and an overflow or a division
   by zero is `T0056` ([legality-4](../../reference/spec/declarations/variables/constants.md#spec.declarations.variables.constants.legality-4)).
   A drop that would run a `Deinit` is not allowed, so `[S(x = 0); 0]` for an `S` with one is `T0055`, as at a
   constant. A call is not allowed, `as` and an interpolated string included, nor an operator on a type that is not a
   primitive scalar: `==` on an enum is a call to `Eq::eq`, which compile-time code may make once RFC-0132 section 4
   allows calls whose callee can be evaluated at compile time, derived or written. A run-time `match` on a parameter
   needs no such call.
3. **Two operations added, for constants too.** Reading a field of a struct, tuple or record, and indexing a fixed
   array with a `u64` by the built-in place projection (RFC-0124 section 3a; a key that is not std's is a call).
   *(Language owner, 2026-12-28: `==` on a type with a derived `Eq` was briefly admitted here and removed. No language
   allows compile-time `==` only for derived equality; the general rule is a call whose callee can be evaluated,
   RFC-0132 section 4's.)* A literal index into a
   `[T; 0]` keeps its static error
   ([fixed-size-arrays.legality-9](../../reference/spec/types/arrays.md#spec.types.fixed-size-arrays.legality-9)),
   checked first; an index out of bounds reached during evaluation is `T0056`. Both extend RFC-0297's list, which
   reads only whole constants and operates only on primitive scalars; the constants chapter's `T0055` list changes with
   them.
4. **Widening.** RFC-0132 section 4 adds comptime function calls once its recursion and allocation questions are
   answered. That accepts more programs and rejects none.

### 1.2 `comptime let`

`comptime let NAME: T := expr;` declares an immutable local binding whose initializer must be comptime-known:

```metel
fun last_index(comptime n: u64) -> u64 {
    comptime let last: u64 := n - 1;      // an error for n = 0, at the call that instantiates it
    last
}
```

- It is scoped as a `let` is, and has no mutable form: there is no `comptime var`.
- It is a value, not a place, used as a constant is: in run-time code only when its type is `Copy` and holds no view or
  reference, otherwise `T0057` ([constants.legality-6](../../reference/spec/declarations/variables/constants.md#spec.declarations.variables.constants.legality-6)).
- At module level it stays an error, `T0054`, and is written `let` (RFC-0297 section 5).
- The separator is `:=`, as for every kept binding (RFC-0136).

### 1.3 When a value is computed

1. **Closed values.** A `comptime let` whose initializer reads no parameter is computed once and is the same
   everywhere, as a constant is. It is computed and checked even in a declaration nothing calls.
2. **Values that read a parameter**, directly or through another `comptime let` (section 2.5.2), are computed once per
   instantiation, keyed by the binding and the instantiation's arguments. Until then the value is an unknown of its type, as the parameter is.
3. **Every `comptime let` of an instantiation is computed**, whatever ordinary branch contains it. In
   `if (n > 0) { comptime let k: u64 := n - 1; .. }`, instantiating with `n = 0` is `T0056`: the condition is a run-time
   branch on a constant and does not guard compile-time evaluation. An ordinary `n - 1` in the same branch keeps its
   run-time semantics and is not evaluated at compile time. `comptime if` (RFC-0132 section 5) is the construct that
   guards evaluation.
4. **A failure** is reported where the value is needed: at the constant, or at the call or type that caused the
   instantiation, with a note at the failing expression and the chain of instantiations that led there.
5. **A value that needs itself**, directly or through a signature or a type, is `T0051` naming the chain, as for
   constants: `let A: [u64; N] := [1]; let N: u64 := A[0];` needs `A`'s type to compute `N`
   ([module graph](../../reference/spec/modules/module-graph.md#checking-order)).
6. **Instantiation is bounded.** A function that calls itself with the same arguments is ordinary recursion. One whose
   instantiations do not close, `fun spin(comptime n: u64) { spin(n + 1) }`, is an error once the chain of new
   instantiations exceeds the implementation's limit, naming the chain. The limit is not part of the language.

### 1.4 Types that exist only at compile time

Types whose values exist only at compile time, `Label` (RFC-0175) and `std::meta`'s kinds (RFC-0095), are not part
of this RFC. Their stage, which follows from their sort with no `comptime` mark, and where their values may go, are
RFC-0293's (section 1); the types themselves are their owners'. *(Language owner, 2026-12-28.)*

## 2. Compile-time parameters

### 2.1 Declaring one

A **compile-time parameter** is a parameter whose argument is a compile-time value. Following RFC-0293 section 1, its
stage follows from its type:

- a type whose values exist at run time too (`u64`, `boolean`, an enum) gives a run-time parameter unless it is marked
  `comptime`: `comptime n: u64`;
- a type whose values exist only at compile time is not this RFC's (section 1.4).

**The stage is fixed at the declaration,** read from the parameter as written: `comptime x: P`, with `P` a type
parameter bounded by `Structural`, is a compile-time parameter whatever `P` is instantiated with, and an unmarked
`x: P` is a run-time one.

Type and row parameters are compile-time too and are RFC-0293's, not this RFC's.

### 2.2 Which types a parameter may have: `Structural`

*(Language owner, 2026-12-28: an opt-in aspect, kept open to becoming automatic. Qualifying by structure, with or
without a visibility condition, qualifying only with all fields public (C++20's structural types), and no user types
were considered.)*

A parameter's type must implement **`Structural`**, a marker aspect of std with no methods, declared as a lang item
(key `structural`, [Lang items](../../reference/spec/attributes/lang-items.md)) with the two existing [aspect
declaration properties](../../reference/spec/declarations/aspects/declaration-properties.md):

```text
@lang::structural    declared derivable aspect Structural requires derived Eq, !Deinit;
```

*(Language owner, 2026-12-28: `Structural` requires a derived `Eq`, and this RFC makes `Eq` derivable, section 2.2a.
Computing identity by calling `Eq` was considered and rejected: a hand-written `eq` need not be reflexive or
transitive, it would be a call at compile time, and instantiation needs a canonical form and unification, which a
yes-or-no `eq` does not give. Requiring `Eq` without `derived`, so that a hand-written `Eq` could disagree with
identity, was also considered.)*

**Identity and `==` agree.** The compiler still decides identity structurally (below). The `derived` entry, which
means what it means for `Copy`'s `requires derived Clone` ([super-aspects](../../reference/spec/declarations/aspects/super-aspects.md)),
makes `derives Structural` require `derives Eq` in the same declaration. A derived `Eq` compares field by field, so two
arguments are the same type argument exactly when `==` says they are equal.

A `Structural` type is one whose values the compiler compares field by field to decide type identity. It is a
field-wise aspect granted the way `Copy` is ([Copy](../../reference/spec/ownership/copy.md)), through the same
mechanisms, not rules of its own:

- **The primitive types.** The integer types, `boolean` and `char` are std's opaque host types and derive it in their
  declarations, with `Eq`, as they derive `Copy` (section 2.2a). This widens
  [opaque-host-types.legality-3](../../reference/spec/functions/native-functions.md#spec.functions.opaque-host-types.legality-3),
  whose only derivable aspect is `Copy` today, to `Eq` and `Structural`. Whether a compile-time-only type such as `Label` is
  `Structural` is its owner's question (RFC-0175).
- **Tuples and records** have it and a derived `Eq` field-wise, exactly when every element does, by the rule that
  gives them `Copy` field-wise.
- **`Array<T, N>`** has it through its declaration, `derives .., Eq(_T), Structural(_T)` (section 2.9.3).
- **Structs and enums** declare it with `derives Structural`, with a flow where generic
  ([declaration-clauses.legality-11 and 12](../../reference/spec/declarations/aspects/declaration-clauses.md#spec.declarations.aspects.declaration-clauses.legality-11),
  which name `Copy` and `Clone` as the field-wise aspects and gain `Eq` and `Structural`):
  `enum Option<T> derives Clone(T), Copy(T), Eq(T), Structural(T)`. The derivation is rejected when a field or payload
  is not `Structural` under the flow, and `derives Structural` without `derives Eq` is the error of a missing derived
  super-aspect, with a fix-it adding it.
- **`requires !Deinit`** excludes a type with a destructor as `Copy`'s `requires derived Clone, !Deinit` does, judged
  per instantiation by the [super-aspect rules](../../reference/spec/declarations/aspects/super-aspects.md): with
  `struct W<T: Discard> derives Eq(T), Structural(T)` and an `extend<T: Discard + !Structural> W<T>: Deinit`, the two are
  disjoint and both are accepted. A super-aspect entry is not a dependency for
  [stratification](../../reference/spec/declarations/aspects/negative-bounds.md#spec.declarations.aspects.negative-bounds.legality-11),
  so this makes no cycle.
- **Not by `extend`.** `Structural` is `declared`, so `extend X: Structural` is an error with a fix-it moving it into
  the declaration, as for every `declared` aspect
  ([legality-1](../../reference/spec/declarations/aspects/declaration-properties.md#spec.declarations.aspects.aspect-declaration-properties.legality-1)).

**Never:** floating-point types (`NaN` is not equal to itself, so equality cannot be identity), references, views,
pointers, `Box`, `List`, `String` and other types that own storage, functions and closures.

**The test is a bound.** `comptime x: P` requires `P: Structural`, checked where the parameter is declared, as any
bound is, with the binders declared before it in scope:

- `comptime x: Option<u8>` and, after `comptime n: u64`, `comptime a: [u8; n]` are accepted;
- `comptime x: T` is accepted when `T: Structural` is a bound in scope, `fun pick<P: Structural>(comptime x: P)`, and
  rejected otherwise; `comptime p: Pair<T>` likewise needs `Pair<T>: Structural`.

A generic parameter type is thus an ordinary bound, and its argument is judged at the call, after substitution.

**Kept open to becoming automatic.** A later RFC may grant `Structural` automatically to every type that could
derive it. Nothing here is special to that end: `Structural` follows the general rules for `declared` and `derivable`
aspects, and `T: !Structural` is a [negative bound](../../reference/spec/declarations/aspects/negative-bounds.md) like
any other. Granting it automatically then adds implementations, which raises the question any new implementation does
for a negative bound, and that RFC answers it as such. Since the aspect comes only from declarations, the automatic
rule would replace that one source and conflict with no written implementation. How a type would keep its
representation out of other modules' type identity, an opt-out, is also that RFC's question. *(Language owner,
2026-12-28: no rule specific to this aspect.)*

**Identity.** Two arguments are the **same** when they are structurally equal, compared in a canonical form: records
by label, whatever order they were written in; tuples and arrays by position; structs by field; enums by declaration,
variant and payload. That equality is the compiler's and calls no `Eq` implementation. Private fields take part in it:
deriving `Structural` is the author's statement that the representation decides identity, as for Rust's
`ConstParamTy`. Diagnostics print a value of a type with private fields by the expression that produced it, not field
by field.

### 2.2a `Eq` is derivable

`Eq` ([Lang items](../../reference/spec/attributes/lang-items.md), key `eq`) gains the `derivable` property, so
`derives Eq` is legal on a struct, an enum and an opaque host type, with a flow where generic, as `Clone`'s:

```text
@lang::eq    derivable aspect Eq { fun eq(&self, other: &Self) -> boolean; }
```

- **A struct** is equal when its fields are, compared with their own `Eq` in declaration order, stopping at the first
  that differs.
- **An enum** is equal when both values are the same variant and their payloads are equal, compared the same way.
- **An opaque host type** is equal when its representations are: the integer types, `boolean` and `char` derive it.
  The floating-point types keep their IEEE 754 `Eq`, written by std, which is not derived, so they are not
  `Structural`.
- **Tuples, records and `Array<T, N>`** have a derived `Eq` field-wise and in index order, exactly when their elements
  are `Eq`.
- **A field that is not `Eq`** under the flow rejects the derivation, as for `Clone`.

`Eq` is not `declared`: a hand-written `extend T: Eq` stays legal, and such a type has `Eq` but no derived `Eq`, so it
cannot derive `Structural`. Which `==` expressions dispatch through `Eq` is the operators chapter's, unchanged here;
deriving `Eq` gives the aspect, as a hand-written implementation does.

### 2.3 Written or inferred

Following RFC-0293 sections 2 to 4, where a compile-time value parameter is written decides how the caller supplies it:

1. **Written,** among a function's parameters, in any position: `fun pad<T>(comptime n: u64, fill: T)`, called
   `pad(4, x)`. The argument fills an ordinary argument slot.
2. **Inferred,** in a function's `< >`: `fun reverse<T, comptime N: u64>(arr: [T; N])`, called `reverse(a)`. A value
   parameter may be inferred only when it is **determined**, after aliases are expanded: it occurs bare as an array
   length in a parameter's type, as a bare argument of a nominal type in a parameter's type (`&Ring<T, N>`), or in
   the result type. One determined only by the result type is inferred when the call has an expected type; otherwise
   the call gives it by hand. A value parameter in `< >` that is not determined is an error at the declaration,
   suggesting it be written. RFC-0293 applies the same rule to types.
3. **Given by hand.** An inferred parameter may be supplied explicitly, positionally with the type arguments:
   `reverse::<i64, 3>(a)`.
4. **Type declarations.** `struct`, `enum`, `aspect` and `type` declarations have no written parameters. Their value
   parameters sit in `< >`, are always allowed there, and are supplied as generic arguments in a type (`Ring<String,
   16>`, `Marker<3>` for a fieldless `Marker`), or inferred from a construction where its fields determine them.
5. **Methods.** In `extend<T, comptime N: u64> Ring<T, N> { fun rotate(&var self, comptime k: u64) .. }`, the receiver
   fixes the `extend` block's parameters and `ring.rotate(3)` writes the method's own. A method's inferred value
   parameters follow item 2, and a turbofish on the call gives only the method's own inferred parameters, never the
   block's.
6. **Rigid and fresh.** Inside a generic body, a caller's own parameter passed as an argument is that rigid parameter,
   so `reverse::<T, N>(a)` in a body with `N` instantiates `reverse` at `N`; the callee's parameters are fresh at each
   call.

There is one way to call each function: the signature fixes the parameter's supply.

### 2.4 Arguments

1. **Comptime-known.** An argument is a comptime-known expression of the parameter's type (section 1.1); a run-time
   value is an error naming the parameter. Section 2.5.2 restricts arguments of parameters that appear in types.
2. **In `< >`**, each argument is parsed as both a type and an expression where it can be either, and resolved by the
   sort of the parameter it fills once names are resolved (RFC-0293 open question 7, decided). An argument parsed only
   as a type is a type; one parsed only as an expression must fill a value parameter. *(Language owner, 2026-12-28;
   Rust's braces and literal-or-path only were considered.)* An expression there is a literal, a path (`Order::Ascending`, a constant, a parameter) or a parenthesized expression, so `<`, `>`
   and `>>` keep closing the list: `Ring<T, (2 * WIDTH)>`, `Flags<(1 < 2)>`, `Outer<Flag<true>>`. A parenthesized
   argument that is also a grouped type, `(u8)`, is resolved by the sort like any other. Row arguments keep their
   grammar, and a turbofish keeps being written only before a call
   ([turbofish.legality-3](../../reference/spec/functions/calls.md#spec.functions.turbofish.legality-3)).
3. **In `( )`**, a written argument is any comptime-known expression.

### 2.5 Using a parameter

1. **As a value.** The parameter is a comptime-known value of its type. Run-time code reads and compares it (RFC-0293
   section 7): `if n > 4`, `match (order)`, `[fill; n]`, an index or a loop bound. It is a value, not a place, and it
   is used in run-time code as a constant is: a type that is not `Copy`, or holds a view, is `T0057` there.
2. **In a type.** A parameter appears in a type in two places only:
   - a `u64` parameter written bare as an array length, `[T; N]`, in every type position;
   - a bare generic argument of a nominal type, `Ring<T, N>`, `Grid<P>`.

   A type that computes from a parameter is an error, whether it is written (`[T; N + 1]`, `Ring<T, (2 * N)>`) or
   would arise by substitution. So a parameter that appears in a type of its declaration, a **type-bearing**
   parameter, takes as argument a closed value or a bare parameter of the caller: `pad(4, x)` and, in a body with
   `comptime n: u64`, `pad(n, x)` are accepted, and `pad(n + 1, x)` is an error, as is `pad(k, x)` after
   `comptime let k: u64 := n + 1`. The rule is applied to every type, written or inferred, and follows dependencies
   through bindings:
   - a `comptime let` **reads a parameter** when its initializer reads one or reads a `comptime let` that does, so
     after `comptime let a: u64 := n; comptime let b: u64 := a + 1;`, `b` is computed from `n` and `[0u8; b]` is an
     error, as written or as the inferred type of `let xs := [0u8; b];`; a `comptime let` that reads no parameter is
     closed, and one that is a bare alias of a parameter (`a` above) counts as that parameter;
   - a parameter is type-bearing also when its declaration's body passes it bare to a type-bearing parameter of
     another declaration, so `fun g(comptime m: u64) { pad(m, 0u8); }` makes `m` type-bearing, and `g(n + 1)` is an
     error as `pad(n + 1, x)` is.

   A parameter that is not type-bearing takes any comptime-known argument. Equality of computed types is RFC-0272's. A closed length mentioning no
   parameter (`[u8; 2 * WIDTH]`) is evaluated as now.

### 2.6 Checking once

The declaration is checked once, for every argument, as it is for every type argument
([Rigid type parameters](../../reference/spec/types/generics/rigid-type-parameters.md)); a body that holds only for
some values is rejected there. *(Ratified 2026-09-27, RFC-0132 section 3.3: checking per instantiation, as Zig does,
would leave a generic function without a checked type until it is called and would check `N` and `T` differently.)*
The rules that read a length's value treat a parameter as unknown:

- **Repeat arrays.** `[expr; N]` with a parameter count needs `expr: Copy`, since `N` may exceed one
  ([fixed-size-arrays.legality-10](../../reference/spec/types/arrays.md#spec.types.fixed-size-arrays.legality-10)
  waives it only for a known count of zero or one).
- **Indexing.** A literal index into a `[T; N]` is checked at run time; the static rejection of literal indices into
  `[T; 0]` ([legality-9](../../reference/spec/types/arrays.md#spec.types.fixed-size-arrays.legality-9)) needs a known
  zero.
- **Patterns.** An array pattern against a `[T; N]` with a parameter length matches by length, since `N` may be any:
  - **Coverage.** A pattern of `k` elements and no rest matches the length `k`; one with `k` elements and a rest
    matches every length from `k` up. A `match` is exhaustive when its arms cover every length from `0` up, so
    `[..]` alone covers, and so do `[]` with `[first, ..rest]`; a pattern is refutable unless it covers every length.
  - **An unnamed rest.** The grammar's `RestPattern` gains a bare `..`, in every array pattern, for a rest that binds
    nothing.
  - **Through a reference** ([matching through a
    reference](../../reference/spec/expressions/patterns/matching-through-a-reference.md)), a named rest binds a view,
    `&[T]` or `&var [T]`, anchored to the scrutinee as a borrow of it is, and element bindings follow that chapter's
    rule.
  - **By value**, the match consumes the array: the bound elements move into their bindings and the other elements are
    dropped in index order when the arm is entered. A named rest is an error, since it would own the computed length
    `N - k`.
  - **Known lengths** keep [fixed-size-arrays.legality-7](../../reference/spec/types/arrays.md#spec.types.fixed-size-arrays.legality-7),
    which rejects an exact count that differs; a body is not rechecked after instantiation.

  *(Replaces the first draft's rule, which rejected exact patterns, and the review round's "as against `[T]`", since a
  bare `[T]` has no values, RFC-0124 section 2.)*
- **Literals.** An array literal is a `[T; N]` only when its element count is that `N`.
- **Arithmetic.** `N - 1` in run-time code is ordinary run-time arithmetic, which panics for `N = 0` when it runs; in a
  `comptime let` it is evaluated per instantiation (section 1.3).
- **Branches.** `if n > 4 { .. }` is a run-time branch on a constant: both arms are checked, and an implementation may
  drop the dead one. Choosing which code is checked is `comptime if`'s (RFC-0132 section 5).

### 2.7 Identity and instantiation

Inside the declaration, a type mentioning a parameter equals another only through the same parameter: `[T; N]` is not
`[T; 3]`. After instantiation, types and functions with the same arguments (section 2.2) are the same, and with
different arguments are distinct: `Ring<T, 16>` is not `Ring<T, 32>`. A compile-time parameter has no run-time
representation; each instantiation sees its argument as a constant. Instantiations of value and type parameters are
collected by one pass (RFC-0132, "Relationship to frontend monomorphization", metel-core#288).

### 2.8 Functions and closures

1. **Function items.** As RFC-0293 section 8 says, a function with a written compile-time parameter is a value of its
   own type (RFC-0275 section 3), called directly with its compile-time arguments checked at that call. It does not
   convert to a written function type, and it does not implement the call aspects
   ([callable types](../../reference/spec/functions/callable-types.md)), so a generic `apply<F: Fn(u64) -> R>(f: F)`
   cannot receive it and pass a run-time argument. `|x| pad(4, x)` fixes the argument and does.
2. **Closures.** A closure in a declaration with a compile-time parameter reads the parameter as the instantiation's
   constant: `fun wrap(comptime n: u64) -> fun(): u64 { || n }`. The closure is instantiated with its enclosing
   declaration, and the parameter is not a field of its environment (RFC-0275 section 1). A closure that passes it on,
   `|| pad(n, 0u8)`, passes a compile-time argument.
3. **Nested functions** see the enclosing declaration's compile-time parameters exactly when they see its type
   parameters, by the existing scope rules.

### 2.9 Implementations, aspects and arrays

1. **Over every value.** `extend<comptime N: u64> Ring<String, N>: Display { .. }` implements an aspect for every
   length. For overlap ([Coherence](../../reference/spec/declarations/aspects/coherence.md)), a parameter unifies with
   every value of its type, so an implementation for `Ring<T, N>` overlaps one for `Ring<T, 3>`, as `T` overlaps `i64`.
   An implementation's target and its aspect's arguments are matched in one substitution, a parameter repeated in
   both included, and a bare value parameter may be an aspect's argument in a bound (`where T: Read<N>`). For a rigid
   value parameter, lookup is conservative as for a rigid type parameter: with `extend Key<0>: Mark;`, `Key<N>: !Mark`
   does not hold in a body with `comptime N: u64`, because `N` may be `0`, and `Key<N>: Mark` does not hold either. As
   RFC-0272 section 3 treats an unknown equality, a value that is not known to differ may match.
2. **Aspects with value parameters.** `aspect Read<comptime K: u64> { type Item; fun read(&self) -> Self::Item; }` is
   one aspect per `K`. A type implementing `Read<1>` and `Read<2>` has two applicable aspects, so `s.read()` is
   ambiguous, `T0013`, as for one aspect applied to different type arguments
   ([static-dispatch-only.legality-1](../../reference/spec/declarations/aspects/index.md#spec.declarations.aspects.static-dispatch-only.legality-1)),
   and `s.Read<1>::read()` selects one
   ([aspect-qualified calls](../../reference/spec/functions/calls.md#aspect-qualified-calls)). A projection
   `T::Item` through a bound `T: Read<1>` is that implementation's. A method with a compile-time parameter, written or
   inferred, is left out of a `dyn` aspect's methods, as a generic method is
   ([object safety](../../reference/spec/declarations/aspects/dyn-aspect.md#object-safety)).
   An implementation's method matches the aspect's in each parameter's stage and supply as well as its type
   ([implementing-an-aspect.legality-12](../../reference/spec/declarations/aspects/implementing-an-aspect.md)): for
   `aspect A { fun m(&self, n: u64); }`, an implementation `fun m(&self, comptime n: u64)` is an error, since a call
   through a bound may pass a run-time `n`.
3. **`[T; N]` as `Array<T, N>`.** *(Language owner, 2026-12-28; keeping `[T; N]` a form of its own was considered.)*
   This RFC gives values as generic arguments, so it takes the
   desugaring RFC-0132 section 3.4 recorded (from RFC-0172). `[T; N]` is shorthand for `Array<T, N>`, declared in std
   as a compiler-owned lang item like `Slice` and `Str`
   ([Lang items](../../reference/spec/attributes/lang-items.md)):

   ```text
   @lang::array    struct Array<_T, comptime _N: u64> derives Clone(_T), Copy(_T), Eq(_T), Structural(_T) { .. }   // N elements, inline
   ```

   Its representation is the compiler's: `N` elements in index order, with no header. Unsizing to `[T]`, the lookup
   through `[T]`, element-wise drop in index order and indexing keep their rules. `Copy` and `Clone` come from the
   declaration, the way `Option`'s do ([Copy](../../reference/spec/ownership/copy.md)): `Copy` when `T` is, and one
   `Clone`, element by element in index order, when `T` is `Clone`. No `extend .. : Copy` is written, which
   [copy.legality-3](../../reference/spec/ownership/copy.md#spec.ownership.copy.legality-3) forbids. This replaces the
   compiler's named rule (metel-core#1811, whose planned `extend` form changes to this declaration). An implementation
   written for `[T; N]` or `Array<T, N>` is one implementation. `[T]` stays shorthand for `Slice<T>`.

   The keys `array` and `structural` join the closed table of lang keys
   ([lang-items.legality-2](../../reference/spec/attributes/lang-items.md)), and the comparison of a keyed
   declaration with its expected shape (legality-4) gains value binders, compared by position, type and stage, and
   derive flows, compared as written. The array literal, repeat array and indexing build and read a `[T; N]` as the
   keyed type's representation. RFC-0124 section 1's plan to grant array `Copy` by `extend` is replaced by this
   declaration.
4. **`List::from_array`** is declared with section 2: `fun from_array<comptime N: u64>(a: [T; N]) -> List<T>`. Moving
   the elements out of an owned array is the consuming operation RFC-0124 leaves to its implementation (#2606).

## 3. What this does not include

- **Comptime function calls** as comptime-known expressions, and `comptime fun` itself (RFC-0132 section 4).
- **`comptime if`** (RFC-0132 section 5) and **`comptime for`** over a row (RFC-0174).
- **Types as values**, `typeinfo` and reflection (RFC-0092); type and row parameters' supply (RFC-0293).
- **Types computed from a parameter** (RFC-0272).
- **Other parameter types**: floats, strings, references and types owning storage (section 2.2).
- **Bounds on a value** (`where N > 0`); **defaults** for a compile-time parameter, which RFC-0248's defaults for
  written parameters would cover.
- **The `@` spelling** of compile-time constructs (`@n: u64`), a direction RFC-0095 records; if adopted, it respells
  `comptime` here with the rest.

## Diagnostics

New errors, with codes assigned at integration:

- an argument that is not comptime-known, naming the parameter and the run-time input;
- a parameter type that is not `Structural`, naming the field, element or type parameter that is not;
- `derives Structural` on a type with a field that is not, or with a `Deinit`; without `derives Eq`, the existing
  missing-derived-super-aspect error;
- `derives Eq` on a type with a field that is not `Eq`, under the flow;
- a value parameter in `< >` that is not determined, suggesting it be written;
- a type computed from a parameter, written or by substitution, naming RFC-0272's scope;
- an instantiation chain past the limit;
- a `comptime let` initializer that is not comptime-known.

Kept: `T0055` for an operation a constant may not perform, `T0056` for a failed evaluation (an overflow, a division
by zero, an index out of bounds), `T0057` for a non-`Copy` value used at run time, `T0051` for a value that depends on
itself, `T0012` for a repeat array over a non-`Copy` element, `T0013` for an ambiguous method, `T0001` for two
different lengths.

## Relationship to other RFCs

- **RFC-0132.** This RFC takes sections 1, 1.1, 1.2 and 3.1 to 3.5. Section 3.6a to 3.6c, label parameters, go to
  RFC-0175, and section 3.6d, the parameter position, is superseded by RFC-0293, whose rule section 2.3 states for
  value parameters. Its section 2 is RFC-0297's already. RFC-0132
  keeps `comptime fun`, `comptime if` and Open Questions 1 to 3. Its Open Question 5 (whether the blanket `Copy`
  implementation suffices) is answered by section 2.9: `Copy` is declared, not implemented. Open Question 7 is answered
  by the ratification carried here.
- **RFC-0293.** This RFC states its sections 1 to 4, 7 and 8 for value parameters of types that exist at both
  stages; RFC-0293 keeps the rest: types, rows, brands, origins, types that exist only at compile time and what
  their values may reach, and the owner's decision that `comptime` on a parameter of such a type is an error.
- **RFC-0297.** Constants are compile-time values. Section 1.1 adds field reads and built-in indexing to their
  operations, which the constants chapter and `T0055` take at integration.
- **RFC-0175.** Owns `Label`, label literals, label parameters (from RFC-0132 section 3.6a to 3.6c), `.[l]` in rows,
  and label equality at compile time. It may follow this RFC's rules where they fit, for example the restriction on
  types computed from a parameter for `.[f(l)]`, but this RFC does not decide them.
- **RFC-0272.** Owns types computed from parameters; section 2.5.2 is the boundary.
- **The aspects chapters.** Section 2.2a makes `Eq` derivable: the `eq` lang item gains `derivable`, the field-wise
  aspects of the declaration-clause flow rules gain `Eq` and `Structural`, and opaque host types may derive `Eq` and
  `Structural` as well as `Copy`. The spec takes these at integration.
- **RFC-0124.** `[T; N]`'s lookup through `[T]`; `List::from_array` (section 2.9.4).
- **RFC-0275.** Function items have their own types; a closure does not capture a compile-time parameter (2.8).

## Alternatives

- **`<const N: u64>`**, Rust's spelling: a second word for compile-time beside `comptime` (RFC-0132 section 3.1).
- **Both positions for one parameter**, equivalent (RFC-0132 section 3.6d): two ways to call one function. RFC-0293
  replaces it with the supply rule.
- **Integer parameters only**, or primitives only: considered; the owner chose comparable data.
- **Constant propagation**, so an ordinary `let` of a literal is known: makes being comptime-known depend on an
  analysis instead of a declaration.
- **`[T; N]: Copy` by a blanket `extend`**, the first draft's form: conflicts with declaring `Copy` where a type is
  declared.
- **Exact patterns rejected** against a parameter length, the first draft's rule: did not settle exhaustiveness or the
  rest's type; matching as a slice does both.

## Open Questions

None. The aspect's name, `Structural`, was confirmed by the owner on 2026-12-28.

---

## Decision

**Outcome:** *(pending)*
