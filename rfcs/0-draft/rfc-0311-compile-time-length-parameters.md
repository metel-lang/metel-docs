---
id: rfc-0311
title: "Compile-Time Length Parameters"
date: '2026-12-28'
status: draft
bucket: core
tracking: 'https://github.com/metel-lang/metel-core/issues/726'
---

> **Status — draft (2026-12-28).** Requested by the language owner for the Storage contract stage (metel-core#726).
> Split from RFC-0132, whose section 3 carried this design since 2026-08-13 and was ratified for this slice on
> 2026-09-27 (RFC-0132 Open Question 7). RFC-0132 as a whole stays under review: its `comptime fun`, recursion,
> allocation and diagnostics questions are not this slice's. The text is restated against the spec as it stands, which
> has changed since section 3 was written: constants are module-level `let` declarations (RFC-0297), lengths are
> `u64` and a closed length such as `[u8; 2 * WIDTH]` is already a constant expression (RFC-0297, RFC-0124), and
> method and index lookup on `[T; N]` take the `[T]` it unsizes to (RFC-0124). Decisions marked **Provisional** are
> the owner's to confirm.

## Summary

A generic parameter list may declare a compile-time length parameter, `comptime N: u64`. `N` stands for a `u64`
known at compile time: it is written bare as an array length, `[T; N]`, and as a value in expressions. It is
inferred from argument types or written as a generic argument, checked once at the declaration, and instantiated per
distinct value. This is what RFC-0053 deferred ("not valid in this RFC — N is not a type parameter"):

```metel
fun reverse<T: Copy, comptime N: u64>(arr: [T; N]) -> [T; N] {
    var out := arr;
    var i: u64 := 0;
    while (i < N) { out[i] = arr[N - 1 - i]; i += 1; }
    out
}

struct Ring<T, comptime N: u64> {
    items: [Option<T>; N],
    head: u64,
}

extend<T: Copy, comptime N: u64> [T; N]: Copy;
```

## Motivation

Without a length parameter, a function over fixed arrays is written once per length or takes a slice and loses the
length. Three items wait on it:

- **Array `Copy` and `Clone` in std** (metel-core#1811, the array half of #263). The spec makes `[T; N]` `Copy` when
  `T` is; the compiler grants it by a named rule because std cannot write `extend<T: Copy, comptime N: u64> [T; N]: Copy`.
- **Fixed-capacity storage** in user code and std: `Ring<T, N>`, `ArrayString<N>`, buffers sized by their type.
- **`List::from_array`** (RFC-0124, deferred here): `fun from_array<comptime N: u64>(a: [T; N]) -> List<T>` moves the
  elements without cloning.

Each needs only a bare `N`; none needs a length computed from one, which is where the difficulty of const generics
lies (section 6).

## 1. Declaring a length parameter

1. **Spelling.** `comptime N: u64` is a generic parameter, written in the same list as type and row parameters and in
   any position among them. *Ratified 2026-09-27 (RFC-0132 §3.1):* the word is `comptime`, the one Metel uses for every
   staged construct, not a separate `const` channel as in Rust.
2. **Type.** The parameter's type is `u64`. **Provisional:** no other type in this slice: not the other integer
   types, `boolean`, `char` or a label (RFC-0132 §3.6 proposes `comptime L: Label`). A length is a `u64`
   ([Sized numeric types](../../reference/spec/types/primitives.md)), and widening the set later accepts more programs and
   rejects none.
3. **Where.** Every generic parameter list admits it: `fun`, `struct`, `enum`, `extend`, `aspect` and `type`
   declarations (RFC-0132 §3.5c). **Provisional:** aspects and type aliases included, so that the rule is the one
   grammar production's and not a list of exceptions.
4. **Scope.** `N` is in scope where the declaration's type parameters are, in the value namespace: an expression or
   a length that names it finds it, and a type position does not. A length parameter and a type parameter of one list
   may not share a name.

## 2. Using a length parameter

1. **As a length.** `N` written bare is an array length: `[T; N]`, `&[T; N]`, `[[u8; N]; 4]`, in every type position.
   A length is a constant expression ([Constants](../../reference/spec/declarations/variables/constants.md)); a
   parameter extends that set with a bare reference to it. A length that mentions a parameter inside a larger
   expression (`[T; N + 1]`, `[T; 2 * N]`) is an error. A closed length that mentions no parameter (`[u8; 2 * WIDTH]`,
   `WIDTH` a constant) is evaluated as now.
2. **As a value.** `N` is an expression of type `u64` whose value is known at compile time. It may be read wherever a
   constant may, in run-time code included: a loop bound, an index, a repeat count `[x; N]`, a generic argument
   (`Ring<T, N>`). Like a constant, it is a value and not a place.
3. **Type identity.** In the declaration's body, `[T; N]` is the same type as `[T; M]` only when the lengths are the
   same parameter. A parameter length is never the same as a literal one (`[T; N]` and `[T; 3]` differ), because the
   body is checked for every `N`. After instantiation, lengths compare by value, as now
   ([fixed-size-arrays.legality-3](../../reference/spec/types/arrays.md#spec.types.fixed-size-arrays.legality-3)).

## 3. Arguments

1. **Inferred.** A call or construction infers `N` the way it infers `T`: by unifying parameter types with argument
   types. `reverse([1, 2, 3])` takes `N = 3` from the literal's type `[i64; 3]`. A length left undetermined after
   inference is an error naming the parameter.
2. **Written.** A generic argument list gives `N` positionally, with the type arguments: `reverse::<i64, 3>(a)`,
   `Ring<String, 16>`. *Narrowed 2026-09-27 (RFC-0132 §3.2):* the argument is an integer literal, a constant of type
   `u64`, or a length parameter in scope. **Provisional:** in an argument list these are the only forms; a computed
   argument is given a name first (`let CAP: u64 := 2 * WIDTH;`, then `Ring<T, CAP>`). A path in an argument list is
   resolved by what it names, a type or a value. The bracketed length slot, where `[` and `;` delimit it, keeps
   admitting closed expressions.
3. **Not run-time values.** A run-time value as a length argument is an error naming the parameter. A comptime
   function call is not admitted (RFC-0132 §3.2 withholds it until its recursion and allocation questions are
   answered); admitting it later accepts more programs.

## 4. Checking and instantiation

1. **Checked at the declaration.** *Ratified 2026-09-27 (RFC-0132 §3.3):* the body is checked once, for every `N`,
   as it is for every `T` ([Rigid type parameters](../../reference/spec/types/generics/rigid-type-parameters.md)), not
   per call site. A body that holds only for some lengths is rejected at the declaration.
2. **Rules that read a length's value.** The rules that depend on a length's value treat a parameter as unknown:
   - **Repeat arrays.** `[expr; N]` with a parameter count needs `expr` to be `Copy`, since `N` may exceed one
     ([fixed-size-arrays.legality-10](../../reference/spec/types/arrays.md#spec.types.fixed-size-arrays.legality-10)
     waives it only for a known count of zero or one). Rust has the same rule.
   - **Indexing.** A literal index into a `[T; N]` is checked at run time; the static rejection of literal indices
     into `[T; 0]` ([legality-9](../../reference/spec/types/arrays.md#spec.types.fixed-size-arrays.legality-9)) applies
     to a known zero length only.
   - **Array patterns.** **Provisional:** an array pattern with a parameter length must have a rest, `[first, ..rest]`;
     an exact pattern, `[a, b, c]`, is an error, since it matches only one `N`
     ([legality-7](../../reference/spec/types/arrays.md#spec.types.fixed-size-arrays.legality-7) compares a known
     count).
   - **Literals.** An array literal is a `[T; N]` only when its element count is that `N`, so a body cannot return
     `[x, y]` as a `[T; N]`.
3. **Instantiation.** Each distinct argument value gives a distinct instantiation, as each distinct type argument
   does: `[T; N]` with `N = 3` is `[T; 3]`. The parameter has no run-time representation; `N` in run-time code is the
   instantiation's constant. Collecting instantiations is the same pass for lengths and types (RFC-0132 §"Relationship
   to frontend monomorphization", metel-core#288).
4. **Methods on `[T; N]`.** `len()` on a `[T; N]` is `N`; the sequence operations and `[]` are `[T]`'s, reached through
   the unsizing lookup of RFC-0124 section 3a, the same for a parameter length as for a literal one.

## 5. Implementations

1. **Over every length.** `extend<T: Copy, comptime N: u64> [T; N]: Copy;` implements an aspect for every length.
   For overlap ([Coherence](../../reference/spec/declarations/aspects/coherence.md)), a length parameter unifies with
   every length, so it overlaps an implementation for `[T; 3]` as `T` overlaps `i64`.
2. **Std's array implementations.** std declares `[T; N]: Copy` when `T: Copy` and `[T; N]: Clone` when `T: Clone`,
   cloning element-wise in index order, replacing the compiler's named rule (metel-core#1811). The spec's statement
   that a fixed array is `Copy` when its elements are does not change; this says who provides it.
3. **`[T; N]` as `Array<T, N>`.** **Provisional:** this slice gives `N` as a generic argument (`Ring<T, 16>`), so it
   also takes RFC-0132 §3.4's last paragraph (moved there from RFC-0172 on 2026-12-26): `[T; N]` is shorthand for
   `Array<T, N>`, the lang item with key `array` ([Lang items](../../reference/spec/attributes/lang-items.md)), and an
   implementation written for either spelling is one implementation. `[T]` stays shorthand for `Slice<T>`.

## 6. What this does not include

- **Lengths computed from a parameter**, `[T; N + 1]`, `[f64; ROWS * COLS]`. Type equality of such expressions is
  RFC-0272's (*ratified 2026-09-27, RFC-0132 §3.4*); a `Matrix<comptime R: u64, comptime C: u64>` stores
  `[[f64; C]; R]` meanwhile.
- **Comptime function calls as arguments** (section 3.3).
- **Parameter types other than `u64`**, labels included (RFC-0132 §3.6a), and the function-parameter position
  `fun f(comptime n: u64, ...)` (RFC-0132 §3.6d), both proposed in RFC-0132 and not part of this slice.
- **Bounds on a length** (`where N > 0`) and default values for one.
- **The `@` spelling** of compile-time constructs (`@N: u64`), a direction RFC-0095 records and RFC-0132 reviews; if
  it is adopted, it respells this parameter with the rest.

## Diagnostics

New errors, with codes assigned at integration:

- a length argument that is not known at compile time, naming the parameter;
- a length parameter used inside a computed length, pointing to the parameter and naming RFC-0272's scope;
- a length left undetermined by inference;
- an exact array pattern against a parameter length.

A repeat array over a non-`Copy` element keeps `T0012`; a type mismatch between two lengths keeps `T0001`.

## Relationship to RFC-0132

This RFC takes RFC-0132 sections 3.1 to 3.5. Section 3.5a's closed lengths are already integrated through RFC-0297's
constants; section 3.5b's representation (a unification variable per length, as for a type) is an implementation
matter. RFC-0132 keeps section 3.6 (labels and the function-parameter position), `comptime let` inside functions,
`comptime fun` and `comptime if`, and its open questions; its Open Question 5 (whether the blanket `Copy`
implementation suffices) is answered by section 5.2 here, and Open Question 7 by the ratification this RFC carries.

## Alternatives

- **`<const N: u64>`**, Rust's spelling and RFC-0053's guess: a second word for compile-time beside `comptime`.
  Rejected (RFC-0132 §3.1).
- **Checking per instantiation**, as Zig does: a generic function would have no checked type until called, and `N`
  and `T` in one list would be checked differently. Rejected (RFC-0132 §3.3).
- **Every integer type, `boolean` and `char`**, as Rust allows: no driver needs them yet (section 1.2).
- **Expressions in an argument list** with a delimiter, Rust's `{ 2 * W }`: one more spelling, for what a named
  constant already writes (section 3.2).

## Open Questions

None blocking. The **Provisional** decisions in sections 1.2, 1.3, 3.2, 4.2 and 5.3 are the owner's to confirm.

---

## Decision

**Outcome:** *(pending)*
