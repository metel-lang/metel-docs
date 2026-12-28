---
id: rfc-0312
title: "Compile-Time Length Parameters"
date: '2026-12-29'
status: draft
bucket: core
tracking: 'https://github.com/metel-lang/metel-core/issues/726'
---

> **Status — draft (2026-12-29).** Requested by the language owner for the Storage contract stage (metel-core#726):
> the minimum that makes `[T; N]` work over every length. It takes RFC-0132 sections 3.1 to 3.5, restated against the
> current spec. RFC-0311 (Compile-Time Values and Parameters, draft) carries the general design reviewed on
> 2026-12-28 and widens this RFC later; the owner's decisions recorded there that apply here are kept: the spelling
> `comptime N: u64`, parenthesized computed arguments in `< >`, and `[T; N]` as the lang item `Array<T, N>`.

## Summary

A generic parameter list may declare a **length parameter**, `comptime N: u64`. `N` stands for a `u64` known at
compile time: it is written bare as an array length and as a type argument, and read as a `u64` value. It is
inferred where it stands bare in a parameter's type, or given with a turbofish. The declaration is checked once, for
every length, and instantiated once per distinct length. `[T; N]` becomes shorthand for the lang item `Array<T, N>`,
whose declaration grants `Copy` and `Clone`.

```metel
fun reverse<T: Copy, comptime N: u64>(arr: [T; N]) -> [T; N] {   // N: inferred from `arr`
    var out := arr;
    var i: u64 := 0;
    while (i < N) { out[i] = arr[N - 1 - i]; i += 1; }
    out
}

struct Ring<T, comptime N: u64> { items: [Option<T>; N], head: u64 }

extend<T, comptime N: u64> Ring<T, N> {
    fun capacity(&self) -> u64 { N }
}

fun zeros<comptime N: u64>() -> [u8; N] { [0u8; N] }

fun main() {
    let a := reverse([1, 2, 3]);                                 // [i64; 3]
    let r: Ring<u8, 16> := Ring(items = [None; 16], head = 0);
    let z := zeros::<4>();                                       // [u8; 4]
}
```

## Motivation

Without a length parameter, a function over fixed arrays is written once per length or takes a slice and loses the
length, and std cannot state what holds for every length:

- **Array `Copy` and `Clone`** (metel-core#1811, the array half of #263). The spec makes `[T; N]` `Copy` when `T` is;
  the compiler grants it by a named rule because nothing can be written for every `N`.
- **Fixed-capacity storage** such as `Ring<T, N>`, and std's implementations over arrays (`Display`, `Eq`).
- **`List::from_array`**, deferred by RFC-0124 to this design.

RFC-0053 deferred the feature ("not valid in this RFC — N is not a type parameter"); RFC-0124's storage contract
leaves the sized-array half to it.

## 1. Declaring a length parameter

1. **Spelling.** `comptime N: u64` is a generic parameter, in the same list as type and row parameters, in any
   position. *(Ratified 2026-09-27, RFC-0132 section 3.1: `comptime` is the one word Metel uses for staging, not a
   second `const`.)* The grammar's `GenericParam` gains the form `"comptime" IDENTIFIER ":" Type`.
2. **Type.** The parameter's type is `u64`, as every length is. Any other type is an error; RFC-0311 widens it.
3. **Where.** `fun`, `struct`, `enum`, `extend` and `type` declarations. An `aspect` with a length parameter is an
   error; RFC-0311 widens it.
4. **Scope.** `N` is in scope where the declaration's type parameters are, in the value namespace: an expression or a
   length that names it finds it, a type position does not. A length parameter and a type parameter of one list may
   not share a name. A method sees its `extend` block's length parameters, as it sees its type parameters.

## 2. Using a length parameter

1. **As a length.** `N` written bare is an array length, in every type position: `[T; N]`, `&[T; N]`,
   `[[u8; N]; 4]`. The grammar's length slot in `BracketArrayType` and the count in `RepeatArray` take a constant
   expression or a bare length parameter.
2. **As a type argument.** `N` written bare is a generic argument of a nominal type: `Ring<T, N>`, `Array<T, N>`.
3. **As a value.** `N` is an expression of type `u64`, used as a `u64` constant is: a loop bound, an index, a repeat
   count `[x; N]`, an operand. It is a value and not a place.
4. **No computed lengths.** A length or a type argument that computes from a parameter, `[T; N + 1]`,
   `Ring<T, (2 * N)>`, is an error. Types computed from parameters, and when two are equal, are RFC-0272's. A closed
   length that mentions no parameter, `[u8; 2 * WIDTH]` with `WIDTH` a constant, is evaluated as now
   ([fixed-size-arrays.legality-3](../../reference/spec/types/arrays.md#spec.types.fixed-size-arrays.legality-3)).

## 3. Arguments

1. **What an argument is.** A length argument is an integer literal, a constant expression of type `u64`
   ([Constants](../../reference/spec/declarations/variables/constants.md)), or a length parameter of the caller written
   bare. A run-time value, or an expression that computes from a parameter (`n + 1`), is an error naming the
   parameter. *(Narrowed 2026-09-27, RFC-0132 section 3.2.)*
2. **Inferred.** A call or a construction infers `N` by unification, as it infers a type parameter: from a parameter's
   type where `N` stands bare as a length or a type argument, and from the result type where the call has an expected
   type. `reverse([1, 2, 3])` takes `N = 3` from `[i64; 3]`.
3. **Given by hand.** A length parameter that is not inferred is given with the type arguments, positionally, by the
   [turbofish](../../reference/spec/functions/calls.md#turbofish): `zeros::<4>()`, `reverse::<i64, 3>(a)`. A length
   left undetermined is an error naming the parameter, as a type parameter is.
4. **In `< >`.** A literal or a path is written bare; any other constant expression is parenthesized, so `<` and `>`
   keep their meaning: `Ring<u8, (2 * WIDTH)>`. An argument is parsed as a type or an expression and resolved by the
   parameter it fills. *(Language owner, 2026-12-28, in RFC-0311.)*
5. **A caller's parameter is rigid.** Inside a body with `comptime N: u64`, `reverse::<T, N>(a)` instantiates
   `reverse` at that `N`; the callee's parameters are fresh at each call.

## 4. Checking once

The declaration is checked once, for every length, as it is for every type argument
([Rigid type parameters](../../reference/spec/types/generics/rigid-type-parameters.md)). A body that holds only for
some lengths is rejected there. *(Ratified 2026-09-27, RFC-0132 section 3.3.)* Where a rule reads a length's value,
a parameter is an unknown `u64`:

- **Type identity.** In the body, `[T; N]` is the same type as `[T; M]` only when `N` and `M` are the same parameter,
  and never the same as `[T; 3]`.
- **Repeat arrays.** `[expr; N]` needs `expr: Copy`, since `N` may exceed one
  ([fixed-size-arrays.legality-10](../../reference/spec/types/arrays.md#spec.types.fixed-size-arrays.legality-10)
  waives it only for a known count of zero or one).
- **Indexing.** A literal index into a `[T; N]` is checked at run time. The static rejection of literal indices into
  `[T; 0]` ([legality-9](../../reference/spec/types/arrays.md#spec.types.fixed-size-arrays.legality-9)) needs a
  known zero.
- **Literals.** An array literal is a `[T; N]` only when its element count is that `N`, so a body cannot return
  `[x, y]` as a `[T; N]`.
- **Patterns.** An array pattern against a `[T; N]` with a parameter length is an error; the body matches a slice of
  it, `&a[0..N]`, instead. Allowing such patterns later accepts more programs and rejects none.
- **Arithmetic.** `N - 1` in a body is ordinary `u64` arithmetic, evaluated at run time: for `N = 0` it panics when
  it runs, as any subtraction does. Nothing in a body is evaluated at compile time per instantiation.

## 5. Instantiation

Each distinct length gives a distinct instantiation, as each distinct type argument does: `[T; N]` with `N = 3` is
`[T; 3]`, and `Ring<T, 16>` is not `Ring<T, 32>`. A length parameter has no run-time representation; each
instantiation sees its argument as a constant. Instantiations of lengths and types are collected by one pass
(RFC-0132, "Relationship to frontend monomorphization", metel-core#288). A generic function used as a value is
instantiated where it is used, as now; a closure reads `N` as its declaration's constant and does not capture it.

## 6. Implementations

1. **Over every length.** `extend<T: Display, comptime N: u64> [T; N]: Display { .. }` implements an aspect for every
   length. For overlap ([Coherence](../../reference/spec/declarations/aspects/coherence.md)), a length parameter
   unifies with every length, so an implementation for `[T; N]` overlaps one for `[T; 3]`, as `T` overlaps `i64`.
   An implementation's target and its aspect's arguments are matched in one substitution.
2. **Lookup with an unknown length is conservative,** as for a rigid type parameter: with `extend Key<0>: Mark;` and
   a body with `comptime N: u64`, neither `Key<N>: Mark` nor `Key<N>: !Mark` holds, since `N` may or may not be `0`.
3. **Methods.** A method with its own length parameter is a generic method, left out of a `dyn` aspect's methods
   ([object safety](../../reference/spec/declarations/aspects/dyn-aspect.md#object-safety)).

## 7. `[T; N]` as `Array<T, N>`

*(Language owner, 2026-12-28, in RFC-0311; keeping `[T; N]` a form of its own was considered.)* `[T; N]` is shorthand
for `Array<T, N>`, declared in std as a compiler-owned lang item like `Slice` and `Str`
([Lang items](../../reference/spec/attributes/lang-items.md)):

```text
@lang::array    struct Array<_T, comptime _N: u64> derives Clone(_T), Copy(_T) { .. }   // N elements, inline
```

- **Representation.** `N` elements in index order, inline, with no header. Array literals, repeat arrays and
  indexing build and read it. Unsizing to `[T]`, lookup through `[T]` (RFC-0124 section 3a) and element-wise drop
  in index order keep their rules.
- **`Copy` and `Clone`** come from the declaration, the way `Option`'s do ([Copy](../../reference/spec/ownership/copy.md)):
  `Copy` when `T` is, and `Clone`, element by element in index order, when `T` is `Clone`. No `extend .. : Copy` is
  written, which [copy.legality-3](../../reference/spec/ownership/copy.md#spec.ownership.copy.legality-3) forbids.
  This replaces the compiler's named rule (metel-core#1811, whose planned `extend` form becomes this declaration).
- **One implementation.** An implementation written for `[T; N]` or for `Array<T, N>` is the same one. `[T]` stays
  shorthand for `Slice<T>`.
- **The key** `array` joins the closed table of lang keys
  ([lang-items.legality-2](../../reference/spec/attributes/lang-items.md)), and comparing a keyed declaration with its
  expected shape (legality-4) gains length parameters, compared by position and type.

`List::from_array` is declared with section 1: `fun from_array<comptime N: u64>(a: [T; N]) -> List<T>`. Moving the
elements out of an owned array is the consuming operation RFC-0124 leaves to its implementation (#2606).

## What this does not include

RFC-0311 (draft) carries each of these, reviewed on 2026-12-28:

- **Other parameter types** than `u64`, the `Structural` aspect and derivable `Eq`.
- **Written compile-time parameters**, `fun pad(comptime n: u64, ..)`, and RFC-0293's supply rule.
- **`comptime let`** and compile-time evaluation per instantiation.
- **Aspects with length parameters.**
- **Array patterns against a parameter length.**

And elsewhere:

- **Types computed from a parameter**, `[T; N + 1]` (RFC-0272).
- **Comptime functions** and **`comptime if`** (RFC-0132).

## Diagnostics

New errors, with codes assigned at integration:

- a length argument that is not a literal, a constant expression or a bare length parameter, naming the parameter;
- a length or type argument computed from a parameter, naming RFC-0272's scope;
- a length parameter whose type is not `u64`, or on an `aspect`;
- an array pattern against a parameter length, suggesting a pattern on a slice of the array.

Kept: `T0001` for two different lengths; `T0012` for a repeat array over a non-`Copy` element; the turbofish's error
for a parameter that is not inferred.

## Relationship to other RFCs

- **RFC-0132.** This RFC takes sections 3.1 to 3.5. RFC-0132 keeps the rest; RFC-0311 takes its sections 1 and 3 in
  general.
- **RFC-0311.** The general design: compile-time values, written parameters, `Structural` parameter types,
  `comptime let`. It widens this RFC and accepts every program this RFC accepts.
- **RFC-0053.** Its deferred `<const N: u64>` is this, spelled `comptime`.
- **RFC-0124.** The storage contract's sized-array half; `List::from_array`.
- **RFC-0172.** `[T]` as `Slice<T>`; `[T; N]` as `Array<T, N>` mirrors it.
- **RFC-0272.** Owns computed lengths; section 2.4 is the boundary.

## Alternatives

- **The general design now** (RFC-0311): reviewed, but with open points on computed types and per-instantiation
  evaluation that this stage does not need. The owner chose the minimum (2026-12-29).
- **`<const N: u64>`**, Rust's spelling: a second word for compile-time (RFC-0132 section 3.1).
- **Checking per instantiation**, as Zig does: a generic function would have no checked type until called
  (RFC-0132 section 3.3).
- **Keeping `[T; N]` a form of its own**, with `Copy` by a named compiler rule: leaves #1811 blocked.

## Open Questions

None.

---

## Decision

**Outcome:** *(pending)*
