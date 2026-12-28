---
id: rfc-0311
title: "Compile-Time Values and Parameters"
date: '2026-12-28'
status: draft
bucket: core
tracking: 'https://github.com/metel-lang/metel-core/issues/726'
---

> **Status — draft (2026-12-28).** Requested by the language owner. It first carried only `comptime N: u64` lengths
> for metel-core#726 (Storage contract); the same day the owner widened it to compile-time values and parameters in
> general, with three decisions:
> - It takes RFC-0132 section 1 (`comptime let`, the comptime-known expressions, when a value is computed) and all of
>   section 3 (compile-time parameters, labels and the parameter position included). `comptime fun` and `comptime if`
>   stay in RFC-0132 with their open questions.
> - It adopts RFC-0293's stage and supply rule for value parameters (section 3). RFC-0293 keeps types, rows, brands,
>   origins, resolved parameters and the Core change.
> - A parameter may have any comparable data type (section 2.2).
>
> The text is restated against the spec as it stands: module-level constants are `let` declarations computed at
> compile time (RFC-0297), lengths are `u64`, and lookup on `[T; N]` goes through `[T]` (RFC-0124). Decisions marked
> **Provisional** are the owner's to confirm.

## Summary

A **compile-time value** is one the compiler knows. Constants are compile-time values today (RFC-0297). This RFC
adds two more: a local `comptime let` binding, and a **compile-time parameter**, a parameter of a declaration whose
argument is a compile-time value. A parameter of a type that exists at both stages is marked `comptime`; a type that
exists only at compile time, such as `Label`, needs no mark. A parameter type is any type whose values can be compared
structurally: integers, `boolean`, `char`, labels, and structs, enums, tuples and arrays of them.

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

enum Order { Ascending, Descending }

fun sorted<comptime order: Order>(xs: &var [i64]) {               // a compile-time enum
    comptime let up: boolean := order == Order::Ascending;
    ..
}

struct Ring<T, comptime N: u64> { items: [Option<T>; N], head: u64 }

extend<T: Copy, comptime N: u64> [T; N]: Copy;

let r: Ring<String, 16> := Ring::new();
let p := pad(4, 0u8);                                              // [u8; 4]
```

## Motivation

- **Fixed-size storage.** Without a length parameter a function over fixed arrays is written once per length or takes
  a slice and loses the length. std cannot write `[T; N]: Copy` and `Clone` (metel-core#1811; the compiler grants them
  by a named rule), `List::from_array` (deferred from RFC-0124), or a `Ring<T, N>`.
- **Compile-time configuration.** A mode, a flag or a small table chosen per instantiation (`sorted<Ascending>`),
  checked once and costing nothing at run time.
- **Labels.** The record model passes a field label to a function (`get(.name, user)`, RFC-0175); a label is a
  compile-time value whose type exists only at compile time.
- **One rule.** RFC-0132 defined comptime values, `u64` lengths and label parameters in three places with three
  admissible sets; RFC-0293 then said where any parameter is written. This RFC states the value half once.

## 1. Compile-time values

### 1.1 What is known at compile time

An expression is **comptime-known** when it is one of:

1. a literal, of a numeric type, `boolean`, `char` or a string type, or a label literal (`.name`, `.0`);
2. a reference to a constant, a module-level `let` (RFC-0297);
3. a reference to a `comptime let` binding in scope (section 1.2);
4. a reference to a compile-time parameter in scope (section 2), inside the declaration that has it; it is known
   though its value is fixed only per instantiation;
5. an operation a constant's initializer may perform, on comptime-known operands: an operator on primitive scalars, a
   field access, an index, and the construction of a struct, enum variant, tuple, record or array, repeat arrays
   included ([Constants](../../reference/spec/declarations/variables/constants.md#spec.declarations.variables.constants.legality-3));
6. a reference to a named function as a value, whose own type has no fields (RFC-0275 section 3).

**Nothing else.** A call is not comptime-known, `as` and interpolated strings included, as for a constant. RFC-0132
section 4 adds comptime function calls once its recursion and allocation questions are answered, which accepts more
programs and rejects none. An ordinary `let` or `var`, and an ordinary parameter, are not comptime-known even when
their value could be computed: being comptime-known is a property of how a binding is declared, not found by constant
propagation.

### 1.2 `comptime let`

`comptime let NAME: T := expr;` declares an immutable local binding whose initializer must be comptime-known:

```metel
fun table<comptime N: u64>() -> [u64; N] {
    comptime let LAST: u64 := N - 1;
    [LAST; N]
}
```

- It is scoped as a `let` is, and has no mutable form: there is no `comptime var`.
- It is a value, not a place, used as a constant is: in run-time code only when its type is `Copy` and holds no view or
  reference ([constants.legality-6](../../reference/spec/declarations/variables/constants.md#spec.declarations.variables.constants.legality-6)).
- At module level it stays an error, `T0054`, and is written `let` (RFC-0297 section 5).
- The separator is `:=`, as for every kept binding (RFC-0136).

### 1.3 When a value is computed

1. **A value that depends on no parameter** is computed once and is the same everywhere, as a constant is.
2. **A value that depends on a parameter** is computed per instantiation. Until then it is an unknown of its type, as
   the parameter is.
3. **A computation that fails**, an overflow or a division by zero, is an error where the value is needed: at the
   constant, or at the call or type that caused the instantiation, with a note at the failing expression
   ([constants.legality-4](../../reference/spec/declarations/variables/constants.md#spec.declarations.variables.constants.legality-4)).
4. **A value that needs itself** is an error naming the chain, as for constants.

### 1.4 Values that exist only at compile time

A type whose values exist only at compile time (a **static-only** type: `Label`, RFC-0175; `std::meta`'s kinds,
RFC-0095) has only comptime-known values. An expression of such a type whose inputs are not comptime-known is an error
naming the run-time input, and such a value is never returned to, stored in or captured by run-time code.

## 2. Compile-time parameters

### 2.1 Declaring one

A **compile-time parameter** is a parameter whose argument is a compile-time value. Following RFC-0293 section 1, its
stage follows from its type:

- a type whose values exist at run time too (`u64`, `boolean`, an enum) gives a run-time parameter unless it is marked
  `comptime`: `comptime n: u64`;
- a static-only type gives a compile-time parameter without a mark: `l: Label`. Writing `comptime` there is accepted
  and says nothing; **Provisional:** it is a warning, not an error.

Type and row parameters are compile-time too and are RFC-0293's, not this RFC's.

### 2.2 Which types a parameter may have

A parameter's type must be a **comparable data type**:

- an integer type, `boolean`, `char`, or a static-only type with equality (`Label`);
- a tuple, record or fixed array whose elements are comparable data types;
- a struct or enum whose fields and payloads all are, and that has no `Deinit` implementation.

**Not:** floating-point types (`NaN` is not equal to itself, so equality cannot be identity), references, views,
pointers, `Box`, `List`, `String` and other types that own storage, functions and closures, and type parameters.

Two arguments are the **same** when they are structurally equal: same type, same variant, equal fields in order. That
equality is the compiler's and does not call an `Eq` implementation. **Provisional:** a struct or enum qualifies by
its structure, with no opt-in. The alternative is an opt-in derive, as Rust's `ConstParamTy`, which keeps a type's
fields out of other modules' type identities but adds a declaration to every such type.

### 2.3 Written or inferred

Following RFC-0293 sections 2 to 4, where a compile-time value parameter is written decides how the caller supplies it:

1. **Written,** among the function's parameters, in any position: `fun pad<T>(comptime n: u64, fill: T)`, called
   `pad(4, x)`. The argument is passed like the others.
2. **Inferred,** in `< >`: `fun reverse<T, comptime N: u64>(arr: [T; N])`, called `reverse(a)`. A value parameter may be
   inferred only when it is **determined**: it occurs bare as the length of an array in a parameter's type, as a bare
   argument of a nominal type in a parameter's type (`&Ring<T, N>`), or in the result type, when the call has an
   expected type. A value parameter in `< >` that is not determined is an error at the declaration, suggesting it be
   written; RFC-0293 applies the same rule to types.
3. **Given by hand.** An inferred parameter may be supplied explicitly, positionally with the type arguments:
   `reverse::<i64, 3>(a)`.
4. **In a type declaration**, `struct`, `enum`, `aspect` and `type`, there are no written parameters: value parameters
   sit in `< >` and are supplied as generic arguments, `Ring<String, 16>`, or inferred from a construction.

There is one way to call each function: the signature fixes the parameter's supply.

### 2.4 Arguments

1. **Comptime-known.** An argument is a comptime-known expression of the parameter's type (section 1.1); a run-time
   value is an error naming the parameter.
2. **In `< >`**, an argument is parsed as a type or an expression and resolved by the parameter's sort (RFC-0293 open
   question 7, decided). **Provisional:** an expression there is a literal, a path (`Order::Ascending`, a constant, a
   parameter) or a parenthesized expression, so `<` and `>` keep their meaning: `Ring<T, (2 * WIDTH)>`,
   `Grid<(Point(x = 1, y = 2))>`. A written argument in `( )` is any comptime-known expression.

### 2.5 Using a parameter

1. **As a value.** The parameter is a comptime-known value of its type. Run-time code reads and compares it (RFC-0293
   section 7): `if n > 4`, `order == Order::Ascending`, `[fill; n]`, an index or a loop bound. It is a value, not a
   place.
2. **In a type.** A parameter appears in a type in two places only:
   - a `u64` parameter written bare as an array length, `[T; N]`, in every type position;
   - a bare generic argument of a nominal type, `Ring<T, N>`, `Grid<P>`.

   A type that computes from a parameter (`[T; N + 1]`, `Ring<T, (2 * N)>`) is an error: equality of such types is
   RFC-0272's. A closed length mentioning no parameter (`[u8; 2 * WIDTH]`) is evaluated as now.
3. **Labels in rows**, `.{ .[l]: T, ..R }`, are RFC-0175's, which makes them the third place a parameter appears in a
   type.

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
- **Array patterns.** **Provisional:** a pattern against a parameter length must have a rest, `[first, ..rest]`; an
  exact pattern `[a, b, c]` is an error, since it matches one `N` only.
- **Literals.** An array literal is a `[T; N]` only when its element count is that `N`.
- **Branches.** `if n > 4 { .. }` is a run-time branch on a constant: both arms are checked, and an implementation may
  drop the dead one. Choosing which code is checked is `comptime if`'s (RFC-0132 section 5).

### 2.7 Identity and instantiation

Inside the declaration, a type mentioning a parameter equals another only through the same parameter: `[T; N]` is not
`[T; 3]`. After instantiation, types and functions with the same arguments (section 2.2) are the same, and with
different arguments are distinct: `Ring<T, 16>` is not `Ring<T, 32>`. A compile-time parameter has no run-time
representation; each instantiation sees its argument as a constant. Instantiations of value and type parameters are
collected by one pass (RFC-0132, "Relationship to frontend monomorphization", metel-core#288).

### 2.8 Functions as values

As RFC-0293 section 8 says: a function with a written compile-time parameter is a value of its own type (RFC-0275
section 3), called directly with its compile-time arguments checked at that call, but it does not convert to a written
function type, whose calls happen at run time. `|x| pad(4, x)` fixes the argument and converts.

### 2.9 Implementations

1. **Over every value.** `extend<T: Copy, comptime N: u64> [T; N]: Copy;` implements an aspect for every length. For
   overlap ([Coherence](../../reference/spec/declarations/aspects/coherence.md)), a parameter unifies with every value
   of its type, so an implementation for `[T; N]` overlaps one for `[T; 3]`, as `T` overlaps `i64`.
2. **std's arrays.** std declares `[T; N]: Copy` when `T: Copy`, and `[T; N]: Clone` when `T: Clone`, cloning in index
   order, replacing the compiler's named rule (metel-core#1811). That a fixed array is `Copy` when its elements are
   stays true; this says who provides it.
3. **`[T; N]` as `Array<T, N>`.** **Provisional:** this RFC gives values as generic arguments, so it takes the
   desugaring RFC-0132 section 3.4 recorded (from RFC-0172): `[T; N]` is shorthand for `Array<T, N>`, the lang item
   with key `array` ([Lang items](../../reference/spec/attributes/lang-items.md)). An implementation written for either
   spelling is one implementation. `[T]` stays shorthand for `Slice<T>`.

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
- a parameter type that is not comparable data, naming the field or element that is not;
- a value parameter in `< >` that is not determined, suggesting it be written;
- a computed type from a parameter, naming RFC-0272's scope;
- an exact array pattern against a parameter length;
- a static-only value reaching run-time code;
- a `comptime let` initializer that is not comptime-known; one that fails keeps the constants' codes (`T0055`, the
  overflow and division errors).

A repeat array over a non-`Copy` element keeps `T0012`; two different lengths keep `T0001`.

## Relationship to other RFCs

- **RFC-0132.** This RFC takes sections 1, 1.1, 1.2 and 3, with 3.6. Its section 2 is RFC-0297's already. RFC-0132
  keeps `comptime fun`, `comptime if` and Open Questions 1 to 3. Its Open Question 5 (whether the blanket `Copy`
  implementation suffices) is answered by section 2.9, and Open Question 7 by the ratification carried here.
- **RFC-0293.** This RFC states its sections 1 to 4, 7 and 8 for value parameters; RFC-0293 keeps the rest and
  supersedes RFC-0132 section 3.6d's equivalence of the two positions, which section 2.3 follows.
- **RFC-0297.** Constants are compile-time values, and their initializer's operations are section 1.1's.
- **RFC-0175.** Owns `Label`, label literals in rows and `.[l]`; its label parameters are section 2's.
- **RFC-0272.** Owns types computed from parameters.
- **RFC-0124.** `List::from_array` is written with section 2.

## Alternatives

- **`<const N: u64>`**, Rust's spelling: a second word for compile-time beside `comptime` (RFC-0132 section 3.1).
- **Both positions for one parameter**, equivalent (RFC-0132 section 3.6d): two ways to call one function. RFC-0293
  replaces it with the supply rule.
- **Integer parameters only**, or primitives only: considered; the owner chose comparable data.
- **Constant propagation**, so an ordinary `let` of a literal is known: makes being comptime-known depend on an
  analysis instead of a declaration.

## Open Questions

None blocking. The **Provisional** decisions in sections 2.1, 2.2, 2.4, 2.6 and 2.9 are the owner's to confirm.

---

## Decision

**Outcome:** *(pending)*
