---
id: rfc-0312
title: "Compile-Time Length Parameters"
date: '2026-12-29'
coverage:
  "1": { spec: "spec.types.length-parameters.legality-1" }
  "2": { spec: "spec.types.length-parameters.legality-2" }
  "3": { spec: "spec.types.length-parameters.legality-3" }
  "4": { spec: "spec.types.length-parameters.legality-5" }
  "5": { spec: "spec.types.length-parameters.dynamics-1" }
  "5.3": { spec: "spec.types.length-parameters.legality-8" }
  "6": { spec: "spec.types.length-parameters.legality-6" }
  "7": { spec: "spec.types.length-parameters.legality-7" }
status: integrated
bucket: core
tracking: 'https://github.com/metel-lang/metel-core/issues/726'
updated: '2026-12-29'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2608'
impl_status: not-started
---

> **Status — draft (2026-12-29).** Requested by the language owner for the Storage contract stage (metel-core#726):
> the minimum that makes `[T; N]` work over every length. It takes RFC-0132 sections 3.1 to 3.5, restated against the
> current spec. RFC-0311 (Compile-Time Values and Parameters, draft) carries the general design reviewed on
> 2026-12-28 and widens this RFC later. The owner's decisions recorded there that apply here are kept: the spelling
> `comptime N: u64`, parenthesized computed arguments in `< >`, and `[T; N]` as the lang item `Array<T, N>`.

> **Review round (2026-12-29): 2 high, 7 medium, 1 low; all addressed.**
> - **High:**
>   - `Array<T, N>` could be built by an ordinary constructor with no elements. The key now fixes the declaration's
>     shape and excludes field construction, projection and destructuring (7.1).
>   - A second lookup at instantiation could change a checked expression's type. Instantiation now keeps the evidence
>     chosen when the body was checked (5.1).
> - **Medium:**
>   - determinacy of `extend` blocks and methods (3.5);
>   - full-list turbofish and expected types with unsizing (3.2, 3.3);
>   - the grammar, and `u64` typing of every argument (1.1, 2.5, 3.4);
>   - arguments validated before an alias erases them (2.4);
>   - the pattern workaround no longer relies on slice patterns (4);
>   - owned iteration with a loop-owned cursor (7.3);
>   - zero lengths and derive flows (7.2).
> - **Low:** function items and local functions (5.3).

> **Status — under review (2026-12-29).** Reviewed 2026-12-29: one round, 2 high, 7 medium, 1 low, all addressed.

> **Status — accepted (2026-12-29).** Accepted by the language owner, 2026-12-29.

> **Status — integrated (2026-12-29).** Integrated into types/arrays.md (Length parameters), lang-items, calls, for-in, copy and clone, 2026-12-29.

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
    let w: [u8; 2] := zeros();                                   // N = 2, from the expected type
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
3. **Where.** `fun`, `struct`, `enum`, `extend` and `type` declarations, and a method's own list. `GenericParams` is
   one production shared by every declaration, so this is a legality rule at the declaration: a length parameter on
   an `aspect` or in any other generic list is an error. RFC-0311 widens it.
4. **Scope.** `N` is in scope where the declaration's type parameters are, in the value namespace: an expression or a
   length that names it finds it, a type position does not. A length parameter and a type parameter of one list may
   not share a name. A method sees its `extend` block's length parameters, as it sees its type parameters.

## 2. Using a length parameter

1. **As a length.** `N` written bare is an array length, in every type position: `[T; N]`, `&[T; N]`,
   `[[u8; N]; 4]`, and a repeat count, `[x; N]`.
2. **As a type argument.** `N` written bare is a generic argument of a nominal type: `Ring<T, N>`, `Array<T, N>`.
3. **As a value.** `N` is an expression of type `u64`, used as a `u64` constant is: a loop bound, an index, an
   operand. It is a value and not a place.
4. **Legal lengths.** After name resolution, every length in a type and every length argument, written or inferred,
   is either a closed `u64` constant expression, which is evaluated
   ([fixed-size-arrays.legality-3](../../reference/spec/types/arrays.md#spec.types.fixed-size-arrays.legality-3)),
   or a single length parameter. Anything that computes from a parameter, `[T; N + 1]`, `Ring<T, (2 * N)>`,
   `[x; N * 2]`, is an error; types computed from parameters, and when two are equal, are RFC-0272's. The rule is
   checked on every argument before a type alias is expanded: with `type Ignore<comptime K: u64> := u8;`,
   `Ignore<(N + 1)>` is an error although the alias would erase `K`. With `type Buf<comptime K: u64> := [u8; K];`,
   `Buf<N>` is `[u8; N]` by ordinary substitution. Since substitution replaces a parameter by a closed value or by
   another parameter, no call, construction or alias can produce a computed length.
5. **Grammar.** The `INT` slots of `BracketArrayType` and `RepeatArray` become `Expression`, restricted by item 4.

## 3. Arguments

1. **What an argument is.** A length argument is an integer literal, a closed constant expression of type `u64`
   ([Constants](../../reference/spec/declarations/variables/constants.md)), or a length parameter of the caller written
   bare (section 2.4). It is type-checked against `u64`: an unsuffixed literal takes `u64`, and `zeros::<1i64>()` is
   `T0001`. A run-time value is an error naming the parameter. *(Narrowed 2026-09-27, RFC-0132 section 3.2.)*
2. **Inferred.** A call or a construction infers `N` by unification, as it infers a type parameter: from a parameter's
   type where `N` stands bare as a length or a type argument, and from the result type when the expected type gives
   the length. `reverse([1, 2, 3])` takes `N = 3` from `[i64; 3]`; `let w: [u8; 2] := zeros();` takes `N = 2`. An
   expected type that only unsizes gives no length: for `fun relay<comptime N: u64>(a: &[u8; N]) -> &[u8; N]`,
   `let s: &[u8] := relay(&a);` infers `N` from `a`, and the result is then unsized to `&[u8]`
   ([unsizing](../../reference/spec/types/sized.md#spec.types.sized.unsizing.legality-1)). A construction such as
   `Ring(items = [None; 16], head = 0)` infers `N = 16` from the field.
3. **Given by hand.** A turbofish gives the full list of the callee's own generic parameters, types and lengths, in
   declaration order, as it does today ([turbofish](../../reference/spec/functions/calls.md#turbofish)):
   `reverse::<i64, 3>(a)`, `zeros::<4>()`. A shorter list, `reverse::<i64>(a)`, is the turbofish's arity error. A
   parameter left undetermined is an error naming it, as a type parameter is.
4. **In `< >`.** A literal or a path is written bare; any other constant expression is parenthesized, so `<` and `>`
   keep their meaning: `Ring<u8, (2 * WIDTH)>`. *(Language owner, 2026-12-28, in RFC-0311.)* An argument that parses
   both as a type and as an expression, a path or a parenthesized form such as `(u8)`, keeps both readings until the
   parameter it fills is known, and is resolved by that parameter's kind: `reverse::<(u8), (2 * WIDTH)>(a)` is a type
   and a length. Row arguments keep their grammar.
5. **`extend` blocks and methods.** Each length parameter of an `extend` block must be determined by the target or
   the implemented aspect's arguments, after alias expansion, as each of its type parameters must be
   ([implementing-an-aspect.legality-18](../../reference/spec/declarations/aspects/implementing-an-aspect.md)):
   `extend<comptime N: u64> Key<0> { .. }` is an error. The receiver fixes the block's parameters; a turbofish on a
   method call gives only the method's own: in `extend<comptime N: u64> Key<N> { fun m<comptime M: u64>(&self, a:
   [u8; M]) -> u64 { N + M } }`, `key.m::<5>(a)` gives `M`.
6. **A caller's parameter is rigid.** Inside a body with `comptime N: u64`, `reverse::<T, N>(a)` instantiates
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
  `[T; 0]` ([legality-9](../../reference/spec/types/arrays.md#spec.types.fixed-size-arrays.legality-9)) applies to a
  known zero, through either spelling, `[T; 0]` or `Array<T, 0>`.
- **Literals.** An array literal is a `[T; N]` only when its element count is that `N`, so a body cannot return
  `[x, y]` as a `[T; N]`.
- **Patterns.** An array pattern against a `[T; N]` with a parameter length is an error, judged after references are
  peeled and aliases expanded, so `match (&a) { [x, ..rest] => .. }` is one too. The error suggests testing `N == 0`,
  `a.get(i)`, or a loop over `&a`. Allowing such patterns later accepts more programs and rejects none.
- **Arithmetic.** `N - 1` in a body is ordinary `u64` arithmetic, evaluated at run time: for `N = 0` it panics when
  it runs, as any subtraction does. Nothing in a body is evaluated at compile time per instantiation.

## 5. Instantiation

1. **Instantiation keeps what checking chose.** Each distinct length gives a distinct instantiation, as each distinct
   type argument does: `[T; N]` with `N = 3` is `[T; 3]`, and `Ring<T, 16>` is not `Ring<T, 32>`. The implementations,
   method candidates and index `Output` selected when the body was checked, with `N` unknown, are the ones every
   instantiation uses; nothing is looked up again with the concrete length. So a key `p` with one
   `SliceIndex<[u8]>` implementation, `Output = u8`, and one for `[u8; 1]`, `Output = u64`, gives `a[p]` the type `u8`
   in `fun read<comptime N: u64>(a: &[u8; N], p: Pos) -> u8`, for `N = 1` too: checking reaches `[u8]` through
   unsizing, since `[u8; N]`'s implementation cannot be proved for every `N`. This is what checking once means for
   type parameters, stated for lengths.
2. **No run-time representation.** A length parameter is erased; each instantiation sees its argument as a constant.
   Instantiations of lengths and types are collected by one pass (RFC-0132, "Relationship to frontend
   monomorphization", metel-core#288).
3. **Functions and closures.** A generic function used as a value is instantiated where it is used, by the rules for
   type parameters ([first-class functions](../../reference/spec/functions/first-class-functions.md)): a receiver of
   type `fun(): [u8; 4]` fixes `zeros` at `N = 4`. `size<comptime N: u64>() -> u64` passed where a `fun(): u64` is
   expected fixes nothing and is an error; `size::<4>` without a call is the turbofish's call-only error, and
   `|| size::<4>()` works. A closure reads the enclosing `N` as its declaration's constant and does not capture it. A
   local named function sees the enclosing generic parameters as the local-function rules say
   ([local-functions.legality-1](../../reference/spec/functions/declarations.md#spec.functions.local-functions.legality-1)),
   lengths included, and otherwise declares its own.

## 6. Implementations

1. **Over every length.** `extend<T: Display, comptime N: u64> [T; N]: Display { .. }` implements an aspect for every
   length. For overlap ([Coherence](../../reference/spec/declarations/aspects/coherence.md)), a length parameter
   unifies with every length, so an implementation for `[T; N]` overlaps one for `[T; 3]`, as `T` overlaps `i64`. An
   implementation's target and its aspect's arguments are matched in one substitution: `Key<N, N>` does not match
   `Key<0, 1>`.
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

1. **The key fixes the declaration.** The declaration keyed `array` has exactly these binders, a type and a length,
   no ordinary fields, and exactly these derive entries. Its storage is the compiler's: `N` elements of `T` in index
   order, inline, with no header. An `Array` value is made only by an array literal, a repeat array or a conversion
   that produces an array; `Array()`, a field projection and a struct pattern on it are errors, through either
   spelling and through aliases. The array rules apply by the key, so `[T; N]` and `Array<T, N>` have one layout, one
   set of anchors, and unsize to `[T]` with the metadata `N`
   ([unsizing](../../reference/spec/types/sized.md#spec.types.sized.unsizing.legality-3)). Comparing a keyed
   declaration with its expected shape ([lang-items.legality-4](../../reference/spec/attributes/lang-items.md)) gains
   length binders, compared by position and type, and the key `array` joins the closed table (legality-2).
2. **`Copy` and `Clone`** come from the declaration, the way `Option`'s do
   ([Copy](../../reference/spec/ownership/copy.md)). A flow names type binders only, so `_N` is never in one:
   `Array<T, N>` is `Copy` when `T` is, and `Clone`, element by element in index order, when `T` is `Clone`, for
   every `N`, `0` included. `Array<H, 0>` for a non-`Clone` `H` is neither; an empty array gains nothing from being
   empty. Nothing writes `extend .. : Copy`, which
   [copy.legality-3](../../reference/spec/ownership/copy.md#spec.ownership.copy.legality-3) forbids. This replaces the
   arrays of the compiler's built-in `Clone` grant
   ([clone.legality-2](../../reference/spec/ownership/clone.md#spec.ownership.clone.legality-2)) and its named `Copy`
   rule (metel-core#1811, whose planned `extend` form becomes this declaration). Dropping a `[T; N]` drops its
   elements in index order; `[open(); 0]` evaluates `open()` once and drops the result, and leaves no element.
3. **Iteration.** A `for` loop over an owned `[T; N]` is built in, as the loop over a slice is: the loop owns the
   array and a cursor. Each step moves the next element into the binding; leaving the loop early drops the elements
   not yet reached, in index order; for `N = 0` the body never runs. The array itself does not implement
   `Iterable<T>`, since an inline array has nowhere to record progress; the spec's statement that it does changes at
   integration ([for-in](../../reference/spec/expressions/control-flow/for-loops.md)).
4. **One implementation.** An implementation written for `[T; N]` or for `Array<T, N>` is the same one. `[T]` stays
   shorthand for `Slice<T>`.
5. **`List::from_array`** is declared with section 1: `fun from_array<comptime N: u64>(a: [T; N]) -> List<T>`. Moving
   the elements out is the consuming operation RFC-0124 leaves to its implementation (#2606).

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

- a length argument that is not a literal, a closed constant expression or a bare length parameter, naming the
  parameter;
- a length or type argument computed from a parameter, naming RFC-0272's scope, also where an alias would erase it;
- a length parameter whose type is not `u64`, or in a generic list other than section 1.3's;
- an `extend` block's length parameter that the target does not determine;
- an array pattern against a parameter length, suggesting a test of `N`, `get` or a loop;
- an `Array` value made, projected or matched as a struct.

Kept: `T0001` for two different lengths and for a length argument that is not a `u64`; `T0012` for a repeat array
over a non-`Copy` element; the turbofish's arity and call-only errors.

## Spec changes at integration

- **Grammar:** `GenericParam`, `BracketArrayType`, `RepeatArray`; `TypeArgs` resolved by kind.
- **`types/arrays.md`:** fixed-size-arrays legality-3, 8 and 10 admit a length parameter; legality-9 stays for a known
  zero; the owned-array loop (section 7.3).
- **Generics and calls:** length parameters, inference and the turbofish (sections 1 to 3); `extend` determinacy.
- **Ownership:** array `Copy` and `Clone` from the declaration; `clone.legality-2` loses arrays.
- **Lang items:** the `array` key and length binders in the shape comparison.
- **For-in:** an owned array is iterated by a built-in loop, not through `Iterable<T>`.

## Relationship to other RFCs

- **RFC-0132.** This RFC takes sections 3.1 to 3.5. RFC-0132 keeps the rest; RFC-0311 takes its sections 1 and 3 in
  general.
- **RFC-0311.** The general design: compile-time values, written parameters, `Structural` parameter types,
  `comptime let`. It widens this RFC and accepts every program this RFC accepts, with one deliberate exception: under
  RFC-0293's supply rule, which RFC-0311 adopts, a length parameter in `< >` that no argument or result type
  determines, `fun size<comptime N: u64>() -> u64`, becomes a written parameter, `fun size(comptime n: u64)`, as
  RFC-0293 moves undetermined type parameters. That move is RFC-0293's migration, not a silent change.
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

**Outcome:** accepted (2026-12-29, language owner) after a review round (2 high, 7 medium, 1 low), all addressed.
Integration confirmation round (2026-12-29): 1 high, 6 medium, 1 low, all fixed in the spec text.
**Target:** v0.18.0, Storage contract stage (design half), closing metel-core#726; the implementation is
metel-core#2608 in the Rewrite backlog, with array `Copy` and `Clone` in std (#1811) and `List::from_array` (#2606).
**Formal model:** RFC-0312 adds a length binder to Core's generic parameters; its formal sketch is deferred to
metel-core#2083, as the stage allows for Core-changing RFCs.
