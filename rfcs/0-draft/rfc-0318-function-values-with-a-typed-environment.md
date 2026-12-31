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

## Summary

A written function type may start with a **capture list of types**, as a closure literal starts with a capture list of
bindings. `[E1, .., En] fun(A): R` is a sized value made of fields of the types `E1` to `En`, in that order, and one
pointer to compiled code. The code is erased; the environment's type is not. A closure literal whose written capture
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
| A C callback with its user data | a code pointer and a typed pointer | none; RFC-0280 maps a closure to a code pointer and an environment by hand |
| Two closures in one place, by value | a common type | `&fun(..)` or `Box<fun(..)>` (RFC-0275 section 4) |

A borrow `&fun(A): B` is `Copy`, but it carries an anchor, so a struct that holds one is generic over the anchor, and it
cannot be a module-level value. A `Box<fun(..)>` allocates and is not `Copy`. What these uses have in common is that the
state's type is known where the callback is stored, and only the code varies. Erasing only the code is enough.

---

## 1. The type

1. **Syntax.** A capture list of types, then the written function type with its qualifiers:
   `[E1, .., En] fun(A): R`, `[E1, ..] var fun(A): R`, `[E1, ..] once fun(A): R`, and `[] fun(A): R` with none. It
   mirrors a closure literal, `[x, &s] |a: A| -> R { .. }`, which writes its captures before its parameters. In a type
   position, `[` followed by a type list, `]` and a function type's qualifiers or `fun` is this form; `[T]` and `[T; N]`
   not followed by one stay the slice and array types, and `[]` is never a slice (open question 1). The parameter
   types, the result, anchor parameters (`[] fun<'s>(&('s) T): ..`) and, once they exist, effect rows (RFC-0245) are
   those of the written function type.
2. **A value type in every position.** A written function type *with* a capture list is a sized, concrete type wherever
   it is written: a parameter, a result, a field, an element, a `let`, a type argument. RFC-0275 section 8 reads a
   written function type *without* one by its position; that reading is unchanged, and the capture list is what tells
   the two apart. A parameter `g: [i64] fun(i64): i64` is therefore not generic.
3. **Representation.** A value is the fields `E1` to `En` in order, laid out as a struct's would be, and one code
   pointer. `[] fun(A): R` is the code pointer alone, one word. The code pointer is never null, so
   `Option<[] fun(A): R>` is one word too, with `None` at the null address.
4. **Facts.** `[E..] fun(A): R` has `Copy`, `Clone`, `Discard`, `Send` and `Sync` when a struct with fields `E1` to `En`
   would have them (RFC-0275 section 2); the code pointer has all of them. It is linear when one of the `Ei` is, and
   must then be written `linear`, as an environment is (RFC-0194). `copy` in the type is an error that says `Copy`
   follows from the fields. It is not `Eq` or `Hash` (open question 2).
5. **Calling.** The bare form implements `Call<A, R>`, `var` implements `CallMut<A, R>` and `once` implements
   `CallOnce<A, R>`, with the implied ones below them (RFC-0161), and the anchor-quantified `for<'s>` form when its type
   names anchors. The code receives the environment's address and the arguments: through `&`, `&var`, or, for `once`,
   taking the value from that address. A call is one indirect call. A field is called as `(op.apply)(x)`, as for any
   callable field.
6. **Anchors.** A capture by reference has a reference type, `[&('a) Config] fun(Request): Response`, under the rules
   for references in that position, elision included. The value lives no longer than its fields allow, as a struct
   with those fields would.

## 2. What converts to it

A value converts to `[E..] fun(A): R` at the places where values already convert: bindings with a type, arguments,
returns, `break` values, ascriptions, struct-literal fields, array-literal elements, and the branches that an expected
type reaches (`spec.types.type-inference.legality-4`). The conversion is never inferred without an expected type. These
convert:

1. **A closure literal with a written capture list** whose fields, in the order of the list, have the types `E1` to
   `En`. Each capture gives the type of the field it makes (RFC-0275 section 1): `[x]` the type of `x`, `[&x]` and
   `[&var x]` a reference to it, and `[name = expr]` the type of `expr`. The types are compared as a struct's field
   types would be, so an anchor in a field may shorten as it does in a struct. The literal's capability is checked as
   for any literal: a body that needs `var` or `once` does not convert to the bare form.
2. **A closure literal with no capture list** converts only to `[] fun(A): R`, and only when it captures nothing. A
   literal that omits its list and captures `Copy` values by value, as `spec.functions.closures.legality-6` allows, has
   no written order for its fields; converting it to a form with captures is an error that suggests writing the list.
3. **A named function**, including an associated function (`Square::grown`), a method used as a function
   (`Point::norm` as `fun(&Point): f64`) and a local function (RFC-0275 section 7a), converts to `[] fun(A): R`. A
   generic function converts once its type arguments are fixed, from the expected type or written: `[] fun(i64): i64`
   accepts `id`, as `id` with `T = i64`. A function generic only over anchors converts to a type that quantifies them,
   compiled once.
4. **A value of another such type with the same capture list**, when the written function types would convert by the
   widening of nested signatures (`spec.functions.callable-types.legality-8`): the qualifiers widen from bare to `var`
   to `once`, and anchors and effect rows widen as they do there. The representation does not change, because the code
   always receives the environment's address (section 1, rule 5).

These do not convert:

- **A literal whose captures have other types, or another order.** `[a, b]` with `a: i64` and `b: boolean` converts to
  `[i64, boolean] fun(..)`, not to `[boolean, i64] fun(..)`. The list in the type is the list in the literal.
- **A value of a generic parameter** `F: Call<..>`, since nothing gives its fields (open question 3).
- **An object** `&fun(..)` or `Box<fun(..)>`: its environment's type is erased.
- **A named environment** (metel-core#2635), whose fields are private; whether one may convert is open question 6.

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

The types of a callable differ in how much of the closure they erase:

| Erased | Type | Size | Use |
|---|---|---|---|
| nothing | the closure's own type; a named environment (#2635) | the fields | `let f := literal`; a generic parameter `g: fun(A): R` |
| the code | `[E..] fun(A): R` | the fields and one word | a stored, copied callback whose state's shape is known |
| the code, with no state | `[] fun(A): R` | one word | a function table, a constant, a C callback |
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

The code uses Metel's calling convention. A function that C or Rust calls needs a foreign convention, which is
RFC-0280's to spell; following the precedent of every language below that has one, it belongs inside the written
type, as a qualifier on `fun` (open question 4). Two shapes then cover the boundary:

- `[] fun(A): R` with a foreign convention is a C function pointer: one code address.
- `[&('a) S] fun(A): R` is a C callback and its user data, with the data typed and its anchor checked. Where a C API
  places the user-data pointer is the API's, so RFC-0280 maps the pair onto the API's parameters; the layout here is
  the field, then the code pointer.

RFC-0280's "a closure as a parameter" becomes a value of one of these types.

---

## What this changes

| Page | Change |
|---|---|
| `functions/callable-types.md` | A new section "Function values with a typed environment": the syntax, the facts, calling, the conversions, and the table of section 3. The position table gains a row: a written function type with a capture list is a value type in every position (amends `legality-20`'s "anywhere else by value is an error") |
| `functions/closures/environments.md` | A literal with a written capture list converts by its fields' types and order (section 2) |
| `functions/closures/capture-semantics.md` | `legality-37` admits a literal converted to an annotated `[E..] fun` at module level |
| `types/sized.md` | No change: the type is sized, and the conversion is not unsizing |
| the type grammar | `[` TypeList? `]` before a function type's qualifiers or `fun` |

## Tests for the design

- A `copy struct` with a `[] fun` field, copied and called through both copies.
- A module-level array of `[] fun` built from named functions and from capture-free literals.
- Two literals with captures of the same types, different bodies, joined by an `if` and stored in one array.
- A `[&('a) S] fun` that outlives `S`: rejected as a struct with that field would be.
- A `var` form that mutates its own field across calls, and a `once` form that moves its field out.
- Errors: captures of other types or in another order, a literal with an omitted list converted to a non-empty form,
  a capturing literal converted to `[]`, a generic `F` converted, `copy` in the type.
- `Option<[] fun(..)>` is one word, and `[i64] fun(..)` is two (size tests).
- A value passed to a `fun(..)` parameter and to a `&fun(..)` parameter.
- `[i64]` as a slice type and `[i64] fun(..)` in the same signature parse as written.

## Interactions

- **RFC-0275 alternative 2**, "show the captures in the type", was rejected because a type made of the captures could
  not select the body. That was the closure's own type. Here the value carries its code, so the body is selected at run
  time, as a table selects it for an object.
- **RFC-0275 section 8.** Its position reading applies to written function types without a capture list; section 1
  rule 2 adds one row.
- **RFC-0275 section 4.** Its error for two closures of different types gains a fix by value when their captures have
  the same types: the `[E..] fun` type, which the message can print.
- **metel-core#2635, named environments.** The nominal way to name an environment, with its code known and its
  fields private; open question 6.
- **RFC-0274 option D, inline objects.** `InlineDyn<A, N>` erases the environment's type and bounds its size; it covers
  closures whose captures differ in type. It is the next row of section 3's table, not a conflict.
- **RFC-0245, effect rows.** The row is part of the written function type, so a value keeps its callee's effects.
- **RFC-0132, comptime**, and **RFC-0297, module-level values.** Section 4 needs only that the value is a constant.
- **RFC-0280, Rust bindings.** Section 5.
- **RFC-0301, `&own`.** A `once` form's code takes its field by value from an address, which is the calling shape
  `&own` names; nothing here depends on it.
- **metel-core#2634, objects of several aspects.** `Dyn<Call<..> + Copy>` would be a copyable object, still unsized
  and behind a pointer. It does not replace a value whose fields are inline.

## Alternatives considered

1. **A std type for the empty case only, `FnPtr<fun(A): R>`** (the first draft). It covers `[] fun` and nothing else:
   a callback with any state still needs a type parameter or a `Box`, and the C callback with user data needs a second
   design. It is a type of its own for one point of a range that one rule covers.
2. **`[] fun` alone, with no other capture list.** A bracket form whose only legal content is empty is a local
   exception, not a rule.
3. **A qualifier for "no state"**, such as Mojo's `thin`. It needs a word, covers only the empty case, and makes one
   qualifier change the type's size.
4. **Captures named in the type**, `.{ lo: i64 } fun(..)`, as a record. The names would be part of the type, so
   renaming a local would break a caller; a list by position matches the literal's own list and its order.
5. **A sized `Dyn` for hidden types with no fields.** It reaches one word only by collapsing a one-entry table into the
   code pointer, it decides "no state" from a layout rather than from the capture list, and it covers no closure with
   state.
6. **A static reference, `&'static fun(A): R`**, with named functions and capture-free literals promoted to constants.
   Metel has no static anchor (RFC-0145 keeps borrows of a `static` local), it costs two words and a double
   indirection per call, and it gives no C function pointer. It is worth having for other reasons and does not conflict.
7. **Inline objects only.** They cover closures of different captures too, but bring a size limit into the type and
   are a larger design; section 3 places them as the next row.
8. **Nothing.** The uses of the motivation stay awkward, and RFC-0280 defines its own pointer type anyway.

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

1. **Where the brackets go.** `[E] fun(A): R` mirrors the literal, but in a type position `[i64]` is also a slice type,
   so `[i64] fun(..)` is told apart only by the token after `]`. `fun[E](A): R`, as in Noir, has no such overlap and
   puts the list after the keyword. The first is proposed; the second is the fallback if the overlap reads badly in
   practice.
2. **Equality.** Rust's and Go's experience suggests no `Eq`, since the address of a function is not a stable identity
   under merging and inlining. A function that compares code addresses on purpose, like `fn_addr_eq`, can be added.
3. **A bound for generic closures.** `fun register<F: Call<..> + Stateless>(f: F)` could convert `f` to `[] fun`. Rust
   has no such bound; it would need a provided aspect for environments with no fields, and a non-empty form would need
   the fields' types as well.
4. **The foreign calling convention**, spelled as a qualifier inside the type, and how RFC-0280 maps a
   `[&S] fun` onto a C API's user-data parameter.
5. **Methods of generic types.** `Wrapper::get` from `extend<T> Wrapper<T>` converts once `T` is fixed. Whether the
   expected type may fix it, as for a generic function in section 2 rule 3, follows the rules for referencing such a
   method as a value, which this RFC does not change.
6. **Named environments.** Whether a value of a named environment (#2635) converts to `[E..] fun` when its fields are
   visible, and how its fields' order is given.
7. **`var` and `once` on `[]`.** A function with no state is callable through `&` any number of times, so `[] var fun`
   adds nothing. Section 1 allows it, so that the qualifiers are one rule; a lint may suggest the bare form.

---

## Decision

**Outcome:** *(pending)*
