---
id: rfc-0318
title: "Function pointers: a capture-free, copyable function type"
date: '2026-12-31'
status: draft
bucket: extended
tracking: 'https://github.com/metel-lang/metel-core/issues/2640'
---

> **Status — draft (2026-12-31).** Started for metel-core#2640, in the v0.18.0 stage Existential types, whose exit
> is this RFC accepted and integrated. Its choices are proposals, not accepted resolutions.

## Summary

A std type `FnPtr<fun(A): R>` holds one code pointer. It is sized, `Copy`, `Send` and `Sync`, and it implements the
callable aspect of the function type it names. A named function, and a closure literal with no captures, convert to it
where one is expected:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
fun inc(x: i64) -> i64 { x + 1 }

copy struct Op { code: i64, apply: FnPtr<fun(i64): i64> }      // a Copy struct with a callback

let OPS: [Op; 2] := [                                          // a module-level table of functions
    Op(code = 1, apply = inc),
    Op(code = 2, apply = |x: i64| -> i64 { x * 2 }),           // no captures, so it converts
];

fun main() {
    let op := OPS[1];                       // copied: one word for the callback
    let n := (op.apply)(20);                // an indirect call, no table and no allocation
}
```

The argument of `FnPtr` is a written function type, read as it is behind any pointer, so its anchors, effect row and
qualifiers follow the rules of written function types and need no rules of their own.

---

## Motivation

RFC-0274 and RFC-0275 made a written function type `fun(A): B` the aspect object `Dyn<Call<..>>`, which is unsized
and never `Copy`. What still copies is a closure's own type, a shared reference `&fun(A): B`, and a parameter written
`copy fun(A): B`, which is generic. None of them covers a callback that is **stored, erased and copied** without a
type parameter:

| Use | What it needs | Today |
|---|---|---|
| A field of a `Copy` struct | one type for every callback, `Copy` | a type parameter per callback, which spreads to every user of the struct |
| A dispatch table, `[?; 16]` | one element type for different functions | `[Box<fun(..)>; 16]`, which allocates per entry and is not `Copy` |
| A module-level table of functions | a constant value | none: a closure is not a constant (`spec.functions.closures.legality-37`) |
| A callback slot at the C or Rust boundary | one code pointer | none; RFC-0280 maps a closure to a code pointer and an environment |
| Two capture-free closures in one place | a common type by value | `&fun(..)` or `Box<fun(..)>` (RFC-0275 section 4) |

A borrow `&fun(A): B` is `Copy`, but it carries an anchor, so a struct that holds one is generic over the anchor, and it
cannot be a module-level value. A `Box<fun(..)>` allocates and is not `Copy`. A capture-free function needs neither:
the code is the whole value.

Rust covers these cases with `fn(A) -> B`, C with function pointers, and C++ by converting a capture-free lambda to a
function pointer.

---

## 1. The type

std declares the type as a lang item:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
@lang::fn_ptr
pub copy struct FnPtr<F: ~Sized> { .. }     // F is a written function type; the field is the code pointer
```

1. **The argument is a written function type**, `fun(A): R`, with its anchor parameters (`fun<'s>(&('s) T): ..`)
   and, once they exist, its effect row (RFC-0245). As a type argument it is read as it is behind a pointer
   (`spec.functions.callable-types.legality-20`), so `FnPtr<fun(i64): i64>` names the code of `Dyn<Call<.{ .0: i64 },
   i64>>`. Any other argument is an error. The qualifiers `var` and `once` are an error that suggests the bare form,
   since a function with no state is callable through `&` and any number of times. `copy` is an error that says
   `FnPtr` is always `Copy`, and `linear` is an error because a value that is `Copy` cannot be linear (RFC-0194).
2. **One word.** A value is the address of compiled code, with no table and no environment. It is never null, so
   `Option<FnPtr<..>>` is one word, with `None` at the null address.
3. **Facts.** `FnPtr<F>` is `Copy`, `Clone`, `Discard`, `Send` and `Sync`, for every `F`. It is not `Eq` or `Hash`
   (open question 2).
4. **Calling.** `FnPtr<fun(A): R>` implements `Call<A, R>`, and so `CallMut` and `CallOnce`, and also
   `for<'s> Call<..>` when its type names anchors. A call `f(x)` is one indirect call. A field is called as
   `(op.apply)(x)`, as for any callable field.

## 2. What converts to it

A value converts to `FnPtr<fun(A): R>` at the places where values already convert: bindings with a type, arguments,
returns, `break` values, ascriptions, struct-literal fields, array-literal elements, and the branches that an expected
type reaches (`spec.types.type-inference.legality-4`). The conversion is never inferred without an expected type of
`FnPtr`. These convert:

1. **A named function**, including an associated function (`Square::grown`), a method used as a function
   (`Point::norm` as `fun(&Point): f64`), and a local function (RFC-0275 section 7a). A generic function converts
   once its type arguments are fixed, from the expected type or written: `FnPtr<fun(i64): i64>` accepts `id`, as
   `id` with `T = i64`. A function generic only over anchors converts to a type that quantifies them, compiled once.
2. **A closure literal with an empty capture list**, whose environment has no fields. Its capability is checked as for
   any literal: a body that needs `var` or `once` does not convert.
3. **A `FnPtr` of another written type**, when the written types would convert by the widening of nested signatures
   (`spec.functions.callable-types.legality-8`) with no change of representation. In practice this is anchors and
   effect rows, since there are no qualifiers to widen.

These do not convert:

- **A closure with any capture**, even of a type with no size, such as `[u]` for `u: ()`. Whether a closure converts
  is read from its capture list, never from a layout.
- **A value of a generic parameter** `F: Call<..>`, since nothing says that `F` has no captures (open question 3).
- **An object** `&fun(..)` or `Box<fun(..)>`: its table cannot be dropped.

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
fun inc(x: i64) -> i64 { x + 1 }
fun id<T>(x: T) -> T { x }

fun main() {
    let a: FnPtr<fun(i64): i64> := inc;
    let b: FnPtr<fun(i64): i64> := id;                          // id with T = i64
    let c: FnPtr<fun(i64): i64> := |x: i64| -> i64 { x * 2 };   // no captures
    let pick: FnPtr<fun(i64): i64> := if (true) { a } else { inc };   // a join by value
    let k := 3;
    let d: FnPtr<fun(i64): i64> := [k] |x: i64| -> i64 { x + k };
    // error: a closure with captures does not convert to FnPtr; use Box<fun(i64): i64>
}
```

## 3. Beside written function types

`FnPtr` is a sized value that implements a callable aspect, so it meets the rest of the design as any closure does:

- **As an argument to a parameter written `fun(A): R`**, which is generic (RFC-0275 section 8), it instantiates the
  callee at `FnPtr<fun(A): R>`, one compiled body for every function pointer.
- **Behind a pointer**, `&FnPtr<F>` converts to `&fun(..)`, and `Box::new(p)` to `Box<fun(..)>`, by packing like
  any other value that implements the aspect.
- **An object does not convert back.** `FnPtr` is a narrower, cheaper kind of callable, not a view of an object.
- **A parameter written `copy fun(A): R`** accepts a `FnPtr`, which is `Copy`.

The choice for a callback is therefore:

| Need | Write |
|---|---|
| The caller's closure, compiled for it | `g: fun(A): R` |
| Any closure, borrowed, dispatched at run time | `g: &fun(A): R` |
| Any closure, owned | `Box<fun(A): R>` |
| A function with no captures, stored, copied or constant | `FnPtr<fun(A): R>` |

## 4. Constants

A module-level `let` may hold a `FnPtr`, or a value that contains one, such as an array or a `copy struct`: its
value is an address known when the program is linked. A closure literal with no captures may initialize it when the
binding's type converts it to `FnPtr`, since the type is then written and not fixed by uses. This amends
`spec.functions.closures.legality-37`, which keeps rejecting a module-level `let` that holds a closure of its own type.
Evaluating such a value at compile time, for example to read a table in a `comptime` block, is RFC-0132's to define;
this RFC needs only that the value is a constant.

## 5. The interop boundary

`FnPtr` uses Metel's calling convention. A pointer that C or Rust calls needs a foreign convention, and is RFC-0280's
to spell, for example as a qualifier on the written type inside `FnPtr`. Such a pointer has the same layout of one
code address, so the boundary only adds a calling convention, and RFC-0280's "a closure as a parameter" becomes a
`FnPtr` and an environment pointer.

---

## What this changes

| Page | Change |
|---|---|
| `functions/callable-types.md` | A new section "Function pointers": the type, its facts, the conversion, and the table of section 3 |
| `functions/closures/environments.md` | An environment with no fields converts to `FnPtr` (section 2) |
| `functions/closures/capture-semantics.md` | `legality-37` admits a capture-free literal converted to an annotated `FnPtr` |
| `attributes/lang-items.md` | The key `@lang::fn_ptr` |
| `types/sized.md` | No change: `FnPtr` is sized, and the conversion is not unsizing |

## Tests for the design

- `copy struct` with a `FnPtr` field copied and called through both copies.
- A module-level array of `FnPtr` built from named functions and from capture-free literals.
- A generic function converted with its type argument fixed by the expected type.
- Errors: a closure with a capture, a `FnPtr<var fun(..)>`, a `FnPtr<linear fun(..)>`, a generic `F` converted.
- `Option<FnPtr<..>>` is one word (a size test).
- A `FnPtr` passed to a `fun(..)` parameter and to a `&fun(..)` parameter.

## Interactions

- **RFC-0275.** Section 4's error for two closures of different types gains a second fix when both are capture-free:
  `FnPtr<fun(..)>`, by value.
- **RFC-0245, effect rows.** The row is part of the written function type in the argument, so a `FnPtr` keeps its
  callee's effects; nothing is added here.
- **RFC-0132, comptime.** Section 4 needs only that a `FnPtr` is a constant.
- **RFC-0280, Rust bindings.** Section 5.
- **RFC-0274 option D, inline objects.** An `InlineDyn<A, N>` that stores small captures inline would cover capturing
  closures. It does not conflict: `FnPtr` is the case with no state, and needs no size limit.
- **metel-core#2634, objects of several aspects.** `Dyn<Call<..> + Copy>` would be a copyable object, but still
  unsized and behind a pointer. It does not replace a one-word value.

## Alternatives considered

1. **Arguments as a record**, `FnPtr<.{ .0: i64 }, i64>`, matching `Call<Args, R>`. It is harder to read, and it needs
   its own rules for anchors and effect rows, which the written function type already has.
2. **A qualifier on the written type**, such as `static fun(i64): i64`. One spelling family with `once` and `var`, but
   it makes the written function type sized in one form and unsized in the others, and the reading by position of
   RFC-0275 section 8 would need an exception. A qualifier also needs a word, and Metel adds none for this.
3. **A provided aspect for capture-free callables**, `F: NoCapture`, with `Dyn<..>` made sized for it. It changes what
   `Dyn` means, and it is the same type with more machinery.
4. **Inline objects (RFC-0274 option D) only.** They cover more, but bring a size limit into the type and are a larger
   design. They can still come later.
5. **Nothing.** The uses of the motivation stay awkward, and RFC-0280 defines its own pointer type anyway.

## Prior art

- **Rust.** `fn(A) -> B` is a sized, `Copy` pointer. Function items and non-capturing closures convert to it.
  Comparing two `fn` pointers is allowed but unreliable, because identical functions may be merged and one function
  may have several addresses; Rust documents this. `extern "C" fn` adds the calling convention.
- **C.** Function pointers, nullable, compared by address.
- **C++.** A capture-free lambda converts to a function pointer, implicitly or with unary `+`.
- **Swift.** `@convention(c)` function types for C callbacks; ordinary function values are reference-counted
  closures.
- **Zig.** `*const fn (i64) i64` is a function pointer; `fn` types themselves are compile-time only.

## Open questions

1. **The name.** `FnPtr` follows Rust. `FunPtr` follows Metel's `fun`, and `Code<..>` says what the value is.
2. **Equality.** Rust's experience suggests no `Eq`, since the address of a function is not a stable identity under
   merging and inlining. Some uses, such as deduplicating handlers, want it.
3. **A bound for capture-free generics.** `fun register<F: Call<..> + Stateless>(f: F)` could convert `f` to a `FnPtr`.
   Rust has no such bound; it would need a provided aspect for environments with no fields.
4. **The foreign calling convention**, and whether it is spelled inside `FnPtr` or as a separate type. RFC-0280's to
   answer, with this RFC's layout.
5. **Methods of generic types.** `Wrapper::get` from `extend<T> Wrapper<T>` converts once `T` is fixed. Whether the
   expected `FnPtr` type may fix it, as for a generic function in section 2 rule 1, or `T` must be written, follows
   the rules for referencing such a method as a value, which this RFC does not change.

---

## Decision

**Outcome:** *(pending)*
