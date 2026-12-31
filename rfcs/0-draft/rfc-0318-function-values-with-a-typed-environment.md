---
id: rfc-0318
title: "Function values with a typed environment: [E] fun(A): R"
date: '2026-12-31'
status: draft
bucket: extended
tracking: 'https://github.com/metel-lang/metel-core/issues/2640'
---

> **Status — draft (2026-12-31).** Started for metel-core#2640, in the v0.18.0 stage Existential types, whose exit
> is this RFC accepted and integrated. Its choices are proposals, not accepted resolutions.
>
> **Revised 2026-12-31 (language owner).** The first draft proposed a std type `FnPtr<fun(A): R>` for functions with
> no captures. This revision replaces it with one general form, a written function type with a capture list,
> `[E1, ..] fun(A): R`: a value made of a typed environment and a code pointer. The case with no captures, `[] fun(A):
> R`, is one code pointer and covers everything `FnPtr` did. `FnPtr` is now alternative 1.
>
> **Revised again 2026-12-31 (language owner).** The bracket form is sugar for a std struct, `Closure<F, Env>` (named
> `Fun` until the name was settled the same day, open question 6), whose first
> argument is the written function type and whose second is the environment's type. Its facts, its size and its place
> in the position table then follow from the ordinary rules for a generic struct, and code may be generic over the
> environment. The same revision admits a `[] linear` form, converts placeholder calls (RFC-0314) and named
> environments (metel-core#2635), and fixes the effect row of the form.

## Summary

A written function type may start with a **capture list of types**, as a closure literal starts with a capture list of
bindings. `[E1, .., En] fun(A): R` is a sized value made of fields of the types `E1` to `En`, in that order, and one
pointer to compiled code. The code is erased; the environment's type is not. The form is sugar for a std struct,
`Closure<fun(A): R, (E1, .., En)>`, so everything it is follows from the rules for a generic struct. A closure literal whose written capture
list has those types converts to it where one is expected, and a named function converts to `[] fun(A): R`, which is
one code pointer:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
fun inc(x: i64) -> i64 { x + 1 }

copy struct Op { code: i64, apply: [] fun(i64): i64 }          // one word for the callback, and Copy

let OPS: [Op; 2] := [                                          // a module-level table of functions
    Op(code = 1, apply = inc),
    Op(code = 2, apply = |x: i64| -> i64 { x * 2 }),           // no captures
];

copy struct Rule { name: i64, test: [i64] fun(i64): boolean }  // a callback with one i64 of state

fun rules(lo: i64, hi: i64) -> [Rule; 2] {
    [
        Rule(name = 1, test = [lo] |x: i64| -> boolean { x >= lo }),
        Rule(name = 2, test = [hi] |x: i64| -> boolean { x <= hi }),   // a different body, the same type
    ]
}
```

The environment is the shape of the state; the code pointer says what to do with it. So two closures with captures of
the same types share a type and keep their own bodies, a struct holds a callback without a type parameter or an
allocation, and a function with no state is the one-word case of the same rule.

---

## Motivation

RFC-0274 and RFC-0275 made a written function type `fun(A): B` the aspect object `Dyn<Call<..>>`, which is unsized
and never `Copy`. Each closure literal has a type of its own (RFC-0275 section 1). Between the two, a callback that is
**stored, copied and chosen at run time, without a type parameter and without an allocation** has no type:

| Use | What it needs | Today |
|---|---|---|
| A field of a `Copy` struct | one type for every callback, `Copy` | a type parameter per callback, which spreads to every user of the struct |
| A dispatch table, `[?; 16]` | one element type for different functions | `[Box<fun(..)>; 16]`, which allocates per entry and is not `Copy` |
| A module-level table of functions | a constant value | none: a closure is not a constant (`spec.functions.closures.legality-37`) |
| Handlers that each keep a little state | one type for closures of the same captures | `Box<fun(..)>`, one allocation each |
| A C callback with its user data | a code pointer and a typed pointer | none; RFC-0280 maps a closure to a code pointer and an environment, with no design |
| Two closures in one place, by value | a common type | `&fun(..)` or `Box<fun(..)>` (RFC-0275 section 4) |

A borrow `&fun(A): B` is `Copy`, but it carries an anchor, so a struct that holds one is generic over the anchor, and it
cannot be a module-level value. A `Box<fun(..)>` allocates and is not `Copy`. What these uses have in common is that the
state's type is known where the callback is stored, and only the code varies. Erasing only the code is enough.

---

## 1. The type

std declares the type as a lang item:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
@lang::closure
pub struct Closure<F: ~Sized, Env> { .. }    // F names the signature; the fields are the environment and the code pointer
```

1. **The signature argument.** `F` is a written function type, with its qualifiers `var`, `once` and `linear`, its
   anchor parameters (RFC-0303) and, once they exist, its effect row (RFC-0245). As a type argument it is read as it
   is behind a pointer (`spec.functions.callable-types.legality-20`): it names the code's signature, and no object is
   formed. Any other argument is an error, and so is `copy`, with a message that `Copy` follows from `Env`.
2. **The environment argument.** `Env` is any sized type. The conversions of section 2 give a tuple type, the fields
   of the closure in order; `()` for none.
3. **The sugar.** `[E1, .., En] q fun(A): R` is `Closure<q fun(A): R, (E1, .., En)>`, for qualifiers `q`, so
   `[i64] fun(i64): boolean` is `Closure<fun(i64): boolean, (i64,)>` and `[] fun(i64): i64` is `Closure<fun(i64): i64, ()>`.
   It mirrors a closure literal, `[x, &s] |a: A| -> R { .. }`, which writes its captures before its parameters. In a
   type position, `[` followed by a type list, `]` and a function type's qualifiers or `fun` is this form; `[T]` and
   `[T; N]` not followed by one stay the slice and array types, and `[]` is never a slice (open question 1). The sugar
   is expanded before a type is read by its position, as an alias is.
   *Presentation.* The sugar is the form a program reads. A diagnostic prints a `Closure` type in the sugar whenever its
   `Env` is a tuple, so `[] fun(A): R` is never shown as `Closure<fun(A): R, ()>`; the struct's name is printed only
   when `Env` is a type parameter or another type. The spec's prose calls `[] fun(A): R` a **function value with no
   environment**, and names the expansion only where it defines the sugar.
4. **A value type in every position.** `Closure<F, Env>` is a struct type, so it is sized wherever it is written: a
   parameter, a result, a field, an element, a `let`, a type argument. A parameter `g: [i64] fun(i64): i64` is not
   generic. RFC-0275 section 8 reads a written function type by its position; that reading is unchanged, and applies to
   the written function types left after the sugar is expanded. The position table gains no row.
5. **Representation.** A value is its environment, laid out as a field of type `Env`, and one code pointer.
   `Closure<F, ()>` is the code pointer alone, one word. The code pointer is never null, so `Option<[] fun(A): R>` is one
   word too, with `None` at the null address.
6. **Facts.** std implements `Copy`, `Clone`, `Discard`, `Send` and `Sync` for `Closure<F, Env>` when `Env` has them, as
   for any struct with a field of type `Env`; the code pointer has all of them. `Closure<F, Env>` is linear when `Env` is,
   or when `F` is written `linear`: `[] linear once fun(): ()` is linear with no fields, as a declared `linear`
   environment is (RFC-0275 section 2), and is then neither `Copy` nor `Discard`. It is not `Eq` or `Hash`, whatever
   `Env` is, since its code has no identity to compare (open question 2), so a struct that holds one does not derive them.
7. **Calling.** `Closure<fun(A): R, Env>` implements `Call<.{ .0: A }, R>`, `var` implements `CallMut` and `once`
   implements `CallOnce`, with the implied ones below them (RFC-0161), and the anchor-quantified `for<'s>` form when
   `F` names anchors (RFC-0303). The code receives the environment's address and the arguments: through `&`, `&var`,
   or, for `once`, taking the value from that address. A call is one indirect call. A field is called as
   `(op.apply)(x)`, as for any callable field.
8. **Anchors.** Two kinds stay apart. Anchors in `Env` belong to the captures and are fixed when the value is made:
   `[&('a) Config] fun(Request): Response` lives no longer than `'a`, as a struct with that field would. Anchors of `F`
   are chosen at each call: `[&('a) Config] fun<'s>(&('s) str): i64`.
9. **The effect row** is `F`'s. A row left out of `F` has the meaning RFC-0245 gives a function type in a type
   argument, not rule 4b's fresh row parameter, since a `Closure` parameter is not generic; a callback that performs
   effects writes them in its type.
10. **Generic over the environment.** Because `Env` is a type argument, code may abstract over the state's shape:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
struct Handlers<E: Copy> { list: List<Closure<fun(Event): boolean, E>> }   // handlers with state of one shape

fun run<E: Copy>(g: Closure<fun(i64): i64, E>, x: i64) -> i64 { g(x) }
run([k] |x: i64| -> i64 { x + k }, 1);                                 // E = (i64,), from the literal
```

## 2. What converts to it

A value converts to `[E..] fun(A): R` at the places where values already convert: bindings with a type, arguments,
returns, `break` values, ascriptions, struct-literal fields, array-literal elements, and the branches that an expected
type reaches (`spec.types.type-inference.legality-4`). The conversion is never inferred without an expected type. These
convert:

1. **A closure literal with a written capture list**, to `Closure<F, Env>` with `Env` the tuple of its fields in the order
   of the list. Each capture gives the type of the field it makes (RFC-0275 section 1): `[x]` the type of `x`, `[&x]`
   and `[&var x]` a reference to it, and `[name = expr]` the type of `expr`. An `Env` that is a type parameter is
   inferred as that tuple; a written `Env` is compared with it as a struct's field types would be, so an anchor in a
   field may shorten as it does in a struct. The literal's capability is checked as for any literal (RFC-0262): a body
   that needs `var` or `once` does not convert to the bare form, and the `var` or `once` form is the slot that permits
   writes to a by-value capture.
2. **A closure literal with no capture list** converts only to `Closure<F, ()>`, and only when it captures nothing. A
   literal that omits its list and captures `Copy` values by value, as `spec.functions.closures.legality-6` allows, has
   no written order for its fields; converting it to a form with captures is an error that suggests writing the list.
3. **A call with placeholders** (RFC-0314), which is a closure literal whose captures RFC-0314 section 2a orders: the
   callee when it is not a declared function, then the receiver, then the written arguments. So `clamp(_, 0, 3)`
   converts to `[i64, i64] fun(i64): i64`, and `clamp(_, lo, hi)` with `lo: i64` and `hi: i64` to the same type.
4. **A value of a named environment** (metel-core#2635) where its constructor is visible, with its fields in the order
   of its declaration. Behind an opaque type (RFC-0252) its fields are not visible and it does not convert, so a
   module keeps its representation private.
5. **A named function**, including an associated function (`Square::grown`) and a local function (RFC-0275 section
   7a), converts to `Closure<F, ()>`. A method is not a value: `Point::norm` for a method with a receiver is `T0003`
   (`spec.functions.associated-functions.legality-1`), and the literal `|p: &Point| -> f64 { p.norm() }`, which
   captures nothing, converts instead. A generic function converts once its type arguments are fixed, from the
   expected type or written: `[] fun(i64): i64` accepts `id`, as `id` with `T = i64`. The type parameters of an
   enclosing `extend` are fixed in the same way as a function's own: `Wrapper::wrap` from `extend<T> Wrapper<T>`
   converts to `[] fun(i64): Wrapper<i64>` with `T = i64` (open question 5). A function generic only over anchors converts to a type that quantifies them,
   compiled once. A generic closure (RFC-0197) converts in the same way, once its binder is fixed; a binder left
   undetermined is an error.
6. **A value of another `Closure` with the same `Env`**, when the written function types would convert by the widening of
   nested signatures (`spec.functions.callable-types.legality-8`): the qualifiers widen from bare to `var` to `once`,
   and anchors and effect rows widen as they do there. The representation does not change, because the code always
   receives the environment's address (section 1, rule 7).

These do not convert:

- **A literal whose captures have other types, or another order.** `[a, b]` with `a: i64` and `b: boolean` converts to
  `[i64, boolean] fun(..)`, not to `[boolean, i64] fun(..)`. The list in the type is the list in the literal.
- **A value of a generic parameter** `G: Call<..>`, since nothing gives its fields; a parameter that wants one is
  written `[] fun(A): R` (open question 3).
- **An object** `&fun(..)` or `Box<fun(..)>`: its environment's type is erased.

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
fun inc(x: i64) -> i64 { x + 1 }
fun id<T>(x: T) -> T { x }

fun main() {
    let a: [] fun(i64): i64 := inc;
    let b: [] fun(i64): i64 := id;                              // id with T = i64
    let c: [] fun(i64): i64 := |x: i64| -> i64 { x * 2 };       // no captures
    let k := 3;
    let m := 5;
    let add: [i64] fun(i64): i64 := [k] |x: i64| -> i64 { x + k };
    let mul: [i64] fun(i64): i64 := [m] |x: i64| -> i64 { x * m };
    let pick := if (k > m) { add } else { mul };                // one type: a join by value, Copy
    let d: [] fun(i64): i64 := [k] |x: i64| -> i64 { x + k };
    // error: the closure captures `k`, so its type is `[i64] fun(i64): i64`, not `[] fun(i64): i64`
    let e: [i64] fun(i64): i64 := |x: i64| -> i64 { x + k };
    // error: the closure captures `k` without a capture list; write `[k]` to convert it
}
```

## 3. Beside the other callable types

`[E..] fun(A): R` is a sized value that implements a callable aspect, so it meets the rest of the design as any closure
does:

- **As an argument to a parameter written `fun(A): R`**, which is generic (RFC-0275 section 8), it instantiates the
  callee at `[E..] fun(A): R`, one compiled body for every value of that type.
- **Behind a pointer**, `&[E..] fun(A): R` converts to `&fun(A): R`, and `Box::new(v)` to `Box<fun(A): R>`, by packing
  like any other value that implements the aspect.
- **An object does not convert back**, since its environment's type is erased.
- **A parameter written `copy fun(A): R`** accepts it when its fields are `Copy`.
- **`copy fun(A): R` outside a parameter**, an error by RFC-0275 section 8 rule 4, gains a fix that allocates nothing:
  when the closure's captures are known, the message suggests `[E..] fun(A): R`, which is `Copy` when they are, before
  the `aspect CopyCall` and `Box<Dyn<CopyCall>>` it suggests today.

The types of a callable differ in how much of the closure they erase:

| Erased | Type | Size | Use |
|---|---|---|---|
| nothing | the closure's own type; a named environment (#2635) | the fields | `let f := literal`; a generic parameter `g: fun(A): R` |
| the code | `[E..] fun(A): R`, that is `Closure<fun(A): R, (E..)>` | the fields and one word | a stored, copied callback whose state's shape is known |
| the code, with no state | `[] fun(A): R`, that is `Closure<fun(A): R, ()>` | one word | a function table, a constant, a C callback |
| the code and the environment's type, within a size | `InlineDyn<Call<..>, N>` (RFC-0274 option D, not proposed) | `N` and one word | a stored closure of any small state |
| the code and the environment | `&fun(A): R`, `Box<fun(A): R>` | a pointer and a table | any closure, borrowed or owned |

## 4. Constants

A module-level `let` may hold a value of `[E..] fun(A): R`, or one that contains it, such as an array or a
`copy struct`, when each field is a value a module-level `let` may hold (RFC-0297). Its code is an address known when
the program is linked. A closure literal may initialize it when the binding's type converts it, since the type is then
written and not fixed by uses. At module level a literal has no local bindings to capture, so its fields come from
capture initializers, `[limit = 10] |x: i64| -> boolean { x < limit }`, or it has none. This amends
`spec.functions.closures.legality-37`, which keeps rejecting a module-level `let` that holds a closure of its own type.
Evaluating such a value at compile time, for example to read a table in a `comptime` block, is RFC-0132's to define;
this RFC needs only that the value is a constant.

## 5. The interop boundary

A `Closure`'s code uses Metel's calling convention. A pointer to code that C calls, or that C hands to Metel, needs C's.
How it is spelled is RFC-0027's (C FFI) to decide, with RFC-0095's reserved `@extern`; this RFC fixes what such a
**foreign code pointer** is, whatever the spelling:

1. **No implicit environment.** C passes a callback's state as a `void*` parameter of the API's choosing, at a position
   the API fixes: glibc's and BSD's `qsort_r` put it in different places. A foreign code pointer is the case with no
   environment, and its user data, if any, is an ordinary parameter of its signature.
2. **The layout of `[] fun(A): R`.** One code address, never null, so `Option` of it is C's nullable function pointer
   in one word.
3. **C types only.** Its parameters and result are types with a C representation, as RFC-0027 lists them.
4. **No silent change of convention.** A Metel function becomes callable from C only where a foreign code pointer is
   expected, and the compiler then emits a shim with C's convention. Unwinding out of the shim aborts the program,
   since C has no unwinding (RFC-0027 section 6).
5. **Calling one runs foreign code**, under what RFC-0026 decides for `unsafe`. A foreign code pointer does not convert
   to `[] fun(A): R` implicitly, since that would hide it.
6. **State crosses through the binding layer.** RFC-0280's "a closure as a parameter, a function pointer and an
   environment" becomes a generated trampoline with C's convention, `tramp(args.., ud: *void)`, and the address of a
   `[&('a) S] fun(A): R`'s environment, placed where the API puts its user data. How long C may keep the callback
   decides `'a`: a callback used during the call borrows, one that C stores needs an owned or static environment. That
   is a fact about each API, which the binding tool has and the type does not.

Two spellings are candidates (open question 4):

- **A qualifier in the signature**, `[] extern(c) fun(i64): i64`, legal only in the `F` of a `Closure` with no
  environment, where it changes the code's convention and carries rules 1 to 5. Every language whose plain function
  type is a code pointer puts the convention there: Rust's `extern "C" fn`, C#'s `delegate* unmanaged[Cdecl]<..>`,
  Zig's `callconv`, D's `extern(C)`, Nim's and Odin's annotations. Swift does too, `@convention(c)`, although its plain
  function type is a closure, as Metel's is.
- **A separate std type**, such as `Extern<fun(i64): i64>`, a lang item that states rules 1 to 5 once and keeps
  `Closure` and written function types free of interop; an `@extern` function converts to it as a Metel function
  converts to `[] fun`. Languages whose plain function type is a closure object do this: Kotlin/Native's
  `CPointer<CFunction<(Int) -> Int>>`, made by `staticCFunction` from functions that capture nothing; Haskell's
  `FunPtr (CInt -> IO CInt)` with its `"wrapper"` and `"dynamic"` imports; Java's upcall stubs, a `MemorySegment`
  whose `Arena` gives its lifetime; Python's ctypes, Julia and Go's cgo.

Either works with `Closure` as a lang item: the compiler owns its representation, and the qualifier would sit in its
first argument. What separates the languages above is whether their plain function type is a code pointer, and Metel's
is not (RFC-0275 section 8), whether the code pointer is a struct or a primitive form.

---

## What this changes

| Page | Change |
|---|---|
| `functions/callable-types.md` | A new section "Function values with a typed environment": `Closure<F, Env>`, the sugar, the facts, calling, the conversions, and the table of section 3. No row is added to the position table: the sugar expands first |
| `functions/callable-types.md`, `legality-20` | Its error for `copy fun(A): R` outside a parameter suggests `[E..] fun(A): R` when the captures are known |
| `functions/first-class-functions.md`, `legality-2` | A generic function's type parameters include those of its enclosing `extend`, fixed by the same three ways (open question 5) |
| `functions/closures/environments.md` | A literal with a written capture list, a placeholder call and a named environment convert by their fields' types and order (section 2) |
| `functions/closures/capture-semantics.md` | `legality-37` admits a literal converted to an annotated `Closure` at module level |
| `attributes/lang-items.md` | The key `@lang::closure` |
| `types/sized.md` | No change: `Closure` is a sized struct, and the conversion is not unsizing |
| the type grammar | `[` TypeList? `]` before a function type's qualifiers or `fun`, as sugar |

## Tests for the design

- A `copy struct` with a `[] fun` field, copied and called through both copies.
- A module-level array of `[] fun` built from named functions and from capture-free literals.
- Two literals with captures of the same types, different bodies, joined by an `if` and stored in one array.
- A `[&('a) S] fun` that outlives `S`: rejected as a struct with that field would be.
- A `var` form that mutates its own field across calls, and a `once` form that moves its field out.
- Errors: captures of other types or in another order, a literal with an omitted list converted to a non-empty form,
  a capturing literal converted to `[]`, a generic `F` converted, `copy` in the type.
- `Wrapper::wrap` from `extend<T> Wrapper<T>` converted with `T` fixed by the expected type, bound polymorphic with a
  bare `let`, and `T0003` where nothing fixes it; `Point::norm` for a method is `T0003`, and a capture-free literal
  calling it converts.
- `Option<[] fun(..)>` is one word, and `[i64] fun(..)` is two (size tests).
- A value passed to a `fun(..)` parameter and to a `&fun(..)` parameter.
- `[i64]` as a slice type and `[i64] fun(..)` in the same signature parse as written, and `[i64] fun(..)` and
  `Closure<fun(..), (i64,)>` are one type.
- A function generic over `E` in `Closure<fun(i64): i64, E>`, called with literals of two capture shapes.
- `clamp(_, 0, 3)` converted to `[i64, i64] fun(i64): i64`; a named environment converted where its constructor is
  visible, and rejected behind an opaque type.
- `[] linear once fun(): ()` is neither `Copy` nor `Discard`, and must be called.

## Interactions

- **RFC-0275 alternative 2**, "show the captures in the type", was rejected because a type made of the captures could
  not select the body. That was the closure's own type. Here the value carries its code, so the body is selected at run
  time, as a table selects it for an object.
- **RFC-0275 sections 1 to 4.** `Closure` is one more target an environment converts to, as packing is. Section 4's rule
  holds: two closures meet in one type only at an expected type, since the conversion is never inferred.
- **RFC-0275 section 8.** Its position reading is unchanged and applies after the sugar is expanded; rule 4's error for
  `copy fun` gains the fix of section 3.
- **RFC-0262, RFC-0273.** The literal's inferred capability is checked against `F`; a capture initializer gives its
  expression's type.
- **RFC-0197, RFC-0198.** A generic closure converts once its binder is fixed (section 2 rule 5). A `let rec` closure
  calls itself through its own code, statically, so erasing the code afterwards changes nothing.
- **RFC-0194, linear closures.** A linear field or a written `linear` makes `Closure` linear (section 1 rule 6). Whether a
  generic struct is linear when its parameter is, which rule 6 relies on for `Env`, is RFC-0194's to state for every
  generic struct (open question 8).
- **RFC-0314, placeholder arguments.** Section 2 rule 3.
- **metel-core#2635, named environments.** Section 2 rule 4: a named environment converts where its constructor is
  visible, in the order of its declaration.
- **RFC-0274 option D, inline objects.** `InlineDyn<A, N>` erases the environment's type and bounds its size, and keeps
  a table for size and drop; `Closure` keeps the type and needs no table. It is the next row of section 3's table, and a
  `Closure` packs into it.
- **metel-core#2634, objects of several aspects.** Its main use, a copyable stored callback written
  `Dyn<Call<..> + Copy>`, is a `Closure` whose fields are `Copy`, sized and with no object. What remains is the case whose
  captures differ in type.
- **RFC-0301, `&own`.** `&own once fun(A): R` takes an unsized closure that the caller stores; `[E..] once fun(A): R`
  is an owned value with its state inline. The `once` form's code takes its field from an address, the shape `&own`
  names; nothing here depends on it.
- **RFC-0252, opaque types.** `-> fun(A): R` hides the closure entirely; `Closure` exposes the state's shape so that the
  value can be stored. A library that wants both writes an opaque type over a `Closure`.
- **RFC-0303, anchor-generic callables.** Section 1 rule 8.
- **RFC-0245, effect rows.** Section 1 rule 9.
- **RFC-0003, `Send` and `Sync`**, which RFC-0275 section 8 checks on the concrete environment, follow from `Env`, which
  stays visible.
- **RFC-0132, comptime**, **RFC-0297, module-level values**, and **RFC-0145, `static`.** Section 4 needs only that the
  value is a constant; a mutable table is a `static` holding a cell of `Closure` values.
- **RFC-0027, C FFI, and RFC-0280, Rust bindings.** Section 5: the rules for a foreign code pointer, its spelling
  left to RFC-0027, and the trampoline that carries a closure's environment as user data.
- **RFC-0026, `unsafe`.** Calling a foreign code pointer is under it (section 5 rule 5).
- **RFC-0232.** Its alias `Fun<Args, Ret>` for the erased callable is withdrawn (open question 6), so the name is not
  used for two types.

## Alternatives considered

1. **A std type for the empty case only, `FnPtr<fun(A): R>`** (the first draft). It covers `[] fun` and nothing else:
   a callback with any state still needs a type parameter or a `Box`, and the C callback with user data needs a second
   design. It is a type of its own for one point of a range that one rule covers.
2. **A primitive form, with no std type** (the first revision of this draft). The bracket form then needs its own
   rules for its facts and size, and a row in RFC-0275's position table, and code cannot be generic over the
   environment, since a capture list has no place for a type variable.
3. **`Closure<Args, R, Env>`, with the arguments and the result as separate parameters**, matching `Call<Args, R>`. A
   function type carries more than its arguments and result: its qualifiers, its anchor parameters and its effect row.
   Separate parameters would need a capability parameter, a way to quantify anchors over the arguments, and a row
   parameter; a written function type as the first argument already has all three.
4. **`[] fun` alone, with no other capture list.** A bracket form whose only legal content is empty is a local
   exception, not a rule.
5. **A qualifier for "no state"**, such as Mojo's `thin`. It needs a word, covers only the empty case, and makes one
   qualifier change the type's size.
6. **Captures named in the type**, `.{ lo: i64 } fun(..)`, as a record. The names would be part of the type, so
   renaming a local would break a caller; a list by position matches the literal's own list and its order.
7. **A sized `Dyn` for hidden types with no fields.** It reaches one word only by collapsing a one-entry table into the
   code pointer, it decides "no state" from a layout rather than from the capture list, and it covers no closure with
   state.
8. **A static reference, `&'static fun(A): R`**, with named functions and capture-free literals promoted to constants.
   Metel has no static anchor (RFC-0145 keeps borrows of a `static` local), it costs two words and a double
   indirection per call, and it gives no C function pointer. It is worth having for other reasons and does not conflict.
9. **Inline objects only.** They cover closures of different captures too, but bring a size limit into the type and
   are a larger design; section 3 places them as the next row.
10. **Nothing.** The uses of the motivation stay awkward, and RFC-0280 defines its own pointer type anyway.

## Prior art

Languages give a function with no state, or with known state, a type in one of three ways:

- **A separate pointer type beside closures.** Rust's `fn(A) -> B` is a sized, `Copy`, non-null pointer; named
  functions and non-capturing closures convert to it, and rustc warns on comparing two, since addresses are not unique
  (`unpredictable_function_pointer_comparisons`; `std::ptr::fn_addr_eq` compares on purpose). C has nullable function
  pointers; C++ converts a capture-free lambda to one, and `std::function` is its owned, erased closure. C# 9 adds
  `delegate*<int, int>` beside heap delegates, with the calling convention inside the type
  (`delegate* unmanaged[Cdecl]<..>`). Zig's `fn` types exist only at compile time and `*const fn` is the pointer, again
  with `callconv` inside. D has `function` and `delegate`, the latter a context and a code pointer: a literal is a
  `function` when it uses no outer variable, and since the two do not convert into each other, a capture-free literal
  failed where a delegate was expected. This RFC never infers the form without an expected type, and its values pass
  to every `fun(..)` parameter (section 3), so the case does not arise.
- **A qualifier on the function type.** Mojo's `thin` function types, which a capturing lambda cannot convert to;
  Swift's `@convention(c)`, beside reference-counted closures; Nim's and Odin's calling-convention annotations.
- **The environment in the type.** Noir writes `fn[Env](A) -> R`, and a closure that captures cannot be passed where
  a plain `fn` is expected. Noir does not erase the code, so its form is closer to a closure's own type; this RFC
  takes the bracket and erases the code.

Languages with a collector, Go, OCaml, Haskell and Java, make every function value a pointer to a closure, so copying
one is copying a pointer and no form with no state is needed. Go compares function values only to `nil`, the same
lesson as Rust's on equality.

## Open questions

1. **Where the brackets go.** Open, with two main candidates; this draft is written in the first. Both keep closure
   literals delimited by pipes, with no keyword.
   - **A, the list before the type (as written here).** The literal is unchanged, `[k] var |x: i64| -> i64 { .. }`,
     and the type is `[i64] var fun(i64): i64`: the list comes first in both. In a type position `[i64]` is also a
     slice type, so the form is told apart by the token after `]`, as an expression already tells a capture list from
     an array literal: `ClosureExpression` is tried before `ArrayLiteral`, so `[k] || { .. }` is a closure. The grammar
     would try the closure type before `BracketArrayType` in the same way, and a type error that involves a one-field
     form would print its expansion as a note. Nothing is migrated; both overlaps stay.
   - **B′, the list after the opening token.** The type is `var fun[i64](i64): i64`, and the literal moves its list
     inside the pipes, `var |[k] x: i64| -> i64 { .. }`, as Swift writes `{ [weak self] x in .. }`. One rule covers
     both: qualifiers, the opening token (`|` or `fun`), the capture list, the parameters. A closure with captures and
     no parameters is `|[k]| { .. }`, and a closure with no captures is unchanged. Neither position overlaps anything:
     `fun[` is never another type, and `[` inside the pipes is never an array, so the expression rule above goes
     away. The literal with both captures and parameters is busier, and the capture lists of the fixtures and the
     spec (about 440) are rewritten, a change of spelling to RFC-0050. With anchors the list stays right after `fun`:
     `fun[&('a) S]<'s>(&('s) str): i64`.

   Option B, `fun[E](A): R` with the literal unchanged, removes the overlap in types but gives up the mirror between
   the literal and its type, which is the reason for the form. Leading the literal with `fun` (`var fun[k](x: i64) ->
   i64 { .. }`), which would also match B, was considered and set aside: closure literals keep their pipes and take no
   keyword. `Closure<fun(..), (i64,)>` can be written out under either candidate.
2. ~~**Equality.**~~ Answered 2026-12-31 (language owner): no `Eq` and no `Hash`, for any `Env`. The address of a
   function is not a stable identity: identical functions may be merged, one function may have several addresses
   across units, and inlining removes it, so an `==` would give answers that change with optimization. Rust warns on
   comparing `fn` pointers for this reason, and Go compares function values only to `nil`. A function that compares
   code addresses on purpose, as Rust's `fn_addr_eq` does, is not part of this RFC and can be proposed on its own.
3. ~~**A bound for generic closures.**~~ Answered 2026-12-31 (language owner): no bound in this RFC. A bound such as
   `G: Call<..> + Stateless` would let generic code convert a `G` it received as a type parameter to `[] fun(A): R`.
   - **The workaround covers most uses.** An API that stores callbacks with no state takes `h: [] fun(A): R`, and the
     conversion happens at the call site, where the literal or the named function is visible. Inside generic code a
     stateless `G` is already better than `[] fun`: it takes no bytes and is called directly. The bound would help only
     generic code that erases a `G` into a table that is not generic, which Rust, with no such bound, also leaves to a
     `fn`-pointer parameter.
   - **Conditions for a later proposal.** The one-word value holds no environment, so the conversion's code makes a
     value of `G` from nothing at each call. That is sound only when a value of `G` means nothing beyond its type, so
     the aspect must be provided by the compiler alone, as RFC-0275 section 2's facts are, and only for closure
     environments that capture nothing and for the types of named functions (RFC-0275 section 3). It must never hold
     for a written type with no fields, which may be a token or a brand (RFC-0290) that this would forge, nor for a
     `linear` environment, which this would duplicate. It is decided from the capture list, never from a layout, so
     that `[x]` with `x: T` does not change at `T = ()`. C++ restricts its test, `std::is_convertible_v<F, R(*)(A)>`,
     to lambda types in the same way.
   - **The extension it would grow into** is a bound that gives the environment's type, such as `G: Call<..> +
     Env<(i64,)>`, converting to `[i64] fun(A): R` by copying the fields; `Stateless` would be `Env<()>`. It exposes
     a closure's field types to generic code and fixes an environment's layout as the tuple of its captures, so it is
     left until a use needs it.
4. **The spelling of the foreign calling convention.** Section 5 fixes what a foreign code pointer is and leaves its
   spelling to RFC-0027, between a qualifier in the signature, `[] extern(c) fun(..)` (Swift's arrangement, the more
   familiar to readers of C, Rust and Zig), and a separate std type, `Extern<fun(..)>` (Kotlin/Native's, which states
   the rules once). The choice turns on a question RFC-0027 meets anyway for layouts: whether RFC-0095 lets an
   attribute or a qualifier appear inside a type.
5. ~~**Methods of generic types.**~~ Answered 2026-12-31 (language owner). A method is never a value, so the question
   concerns associated functions without a receiver. `spec.functions.first-class-functions.legality-2` fixes a
   generic function's type parameters by an expected type, a concrete parameter position or a bare `let` that stays
   polymorphic, and speaks of the function's own generics; a function in `extend<T> Wrapper<T>` has the `extend`'s
   `T` as well, which a path cannot write (`Wrapper<i64>::wrap` is not an expression, and turbofish is followed by a
   call). Its type parameters, the enclosing `extend`'s included, are fixed by the same three, and anywhere else the
   name is `T0003`. The signature of `wrap` is `<T>(x: T) -> Wrapper<T>` whichever binder gives `T`, as
   `legality-11` already treats a bound on an enclosing `extend` as the function's own. Rust does the same:
   `let f: fn(i32) -> Vec<i32> = Vec::new;`.
6. ~~**The name.**~~ Answered 2026-12-31 (language owner): `Closure<F, Env>`, with the key `@lang::closure`. It says
   what the value is, code and an environment, and does not suggest that it is the general function type, which
   `fun(A): R`, an unsized `Dyn<Call<..>>`, is; `Fun` would have, and would have differed from the keyword only by case.
   The empty case reads oddly as a closure, so it is presented only as the sugar (section 1 rule 3). A std alias for it,
   such as `FunPtr<F>`, is not added: it would be a third spelling of one type. RFC-0232's `Fun<Args, Ret>`, an alias of
   the erased callable that the spec never defined, is withdrawn on the same day as a second spelling of `fun(A): R`.
7. ~~**`var` and `once` on `[]`.**~~ Answered 2026-12-31 (language owner): legal, with a lint for later.
   `[] var fun(A): R` and `[] once fun(A): R` hold no value that `[] fun(A): R` does not, since it widens to both
   (section 2 rule 6) and a literal with no captures never needs either; they only take abilities from the holder. They
   stay legal because generic code reaches them, `Closure<once fun(), E>` at `E = ()`, and an error there would break
   the rule that `Closure`'s facts are a struct's; because `[] linear once fun(): ()` gives `once` its meaning, an
   obligation with no fields (RFC-0275 section 2); and because a ban would be a local exception to one rule for
   qualifiers. When Metel has lints (`@warn` and `@allow` are reserved, RFC-0095), a lint suggests `[] fun(A): R` where
   the program writes the empty environment itself, `[] var fun(..)`, `[] once fun(..)` or `Closure<var fun(..), ()>`,
   without `linear`; never on a `Closure<.., E>` instantiated at `()`, whose author wrote `E`.
8. **Linearity of a generic struct.** Section 1 rule 6 makes `Closure<F, Env>` linear when `Env` is. RFC-0194 states
   linearity for environments and declared types; whether a generic struct is linear exactly when an argument in a
   field is, or must be declared so, is its question for every generic struct, and `Closure` follows the answer.

---

## Decision

**Outcome:** *(pending)*
