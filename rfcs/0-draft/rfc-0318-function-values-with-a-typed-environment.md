---
id: rfc-0318
title: "Function values with a typed environment: Closure<F, Env>"
date: '2026-12-31'
status: draft
bucket: extended
tracking: 'https://github.com/metel-lang/metel-core/issues/2640'
---

> **Status — draft (2026-12-31).** Started for metel-core#2640, in the v0.18.0 stage Existential types. Since
> 2027-01-02 it is settled in the theme Function representation review, planned for v0.19.0 (metel-core#2642), after
> Comptime and the effects themes, whose exit is this RFC accepted and integrated with the review. Its choices are
> proposals, not accepted resolutions.
>
> **Revised 2026-12-31 (language owner).** The first draft proposed a std type `FnPtr<fun(A): R>` for functions with
> no captures. A revision replaced it with one general form, a value made of a typed environment and a code pointer,
> whose case with no captures is one code pointer and covers everything `FnPtr` did. `FnPtr` is now alternative 1.
>
> **Revised again 2026-12-31 (language owner).** The general form is a std struct, `Closure<F, Env>` (named `Fun`
> until the name was settled the same day, open question 6), whose first argument is the written function type and
> whose second is the environment's type. Its facts, its size and its place in the position table then follow from the
> ordinary rules for a generic struct, and code may be generic over the environment. The same revision admits a
> `linear` form, converts placeholder calls (RFC-0314) and named environments (metel-core#2635), and fixes the effect
> row of the form.
>
> **Revised a third time 2026-12-31 (language owner).** The struct is the spelling the rules are written in, and the
> capture-list sugar, `[E1, ..] fun(A): R`, is no longer part of the proposal: whether to add it, for a non-empty
> environment only, is deferred to a later RFC (open question 1, 2027-01-01). `Env` defaults to `()`, and a
> left-out `Env` follows the elision of type parameters that RFC-0143 decided on 2026-12-24 for allocators: the default
> in a field, any environment in a parameter (section 1 rule 3). The function value with no environment is then
> `Closure<fun(A): R>` where it is stored, with no new word and no bracket. The revision also orders the captures of a
> composition chain (section 2 rule 3) and keeps `CallDefaults` out of `F` (section 1 rule 1). The prior-art report
> behind it is `reports/rfc-0318-prior-art-2026-12-31/` (metel-docs-internal).
>
> **Revised 2027-01-01 (language owner).** Open question 4 is answered with a std lang item for foreign code
> pointers, `Extern<fun(..)>` (section 5), and open question 8 with the existing class computation and a field rule
> for the code pointer (section 1 rule 6).

## Summary

std declares a struct for a function value whose environment's type is known:
`Closure<F, Env := ()>`, where `F` is a written function type and `Env` the type of the state. A value is its
environment and one pointer to compiled code. The code is erased; the environment's type is not. A closure literal
whose written capture list has the types of `Env` converts to it where one is expected, and a named function converts
to `Closure<fun(A): R>`, which is one code pointer:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
fun inc(x: i64) -> i64 { x + 1 }

copy struct Op { code: i64, apply: Closure<fun(i64): i64> }   // Env = (): one word, and Copy

let OPS: [Op; 2] := [                                         // a module-level table of functions
    Op(code = 1, apply = inc),
    Op(code = 2, apply = |x: i64| -> i64 { x * 2 }),          // no captures
];

copy struct Rule { name: i64, test: Closure<fun(i64): boolean, (i64,)> }   // one i64 of state

fun rules(lo: i64, hi: i64) -> [Rule; 2] {
    [
        Rule(name = 1, test = [lo] |x: i64| -> boolean { x >= lo }),
        Rule(name = 2, test = [hi] |x: i64| -> boolean { x <= hi }),   // a different body, the same type
    ]
}
```

The environment is the shape of the state; the code pointer says what to do with it. So two closures with captures of
the same types share a type and keep their own bodies, a struct holds a callback without a type parameter or an
allocation, and a function with no state is the zero case of the same struct, written by leaving `Env` out.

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
pub struct Closure<F: ~Sized, Env := ()> { .. }   // F names the signature; the fields are the environment and the code pointer
```

1. **The signature argument.** `F` is a written function type, with its qualifiers `var`, `once` and `linear`, its
   anchor parameters (RFC-0303) and, once they exist, its effect row (RFC-0245). As a type argument it is read as it
   is behind a pointer (`spec.functions.callable-types.legality-20`): it names the code's signature, and no object is
   formed. Any other argument is an error, and so are `copy`, with a message that `Copy` follows from `Env`, and an
   aspect added to the function type, such as RFC-0265's `CallDefaults<..>`: the value holds one code pointer, which
   has one entry.
2. **The environment argument.** `Env` is any sized type. The conversions of section 2 give a tuple type, the fields
   of the closure in order, and `()` for none.
3. **The default and its elision.** `Env` defaults to `()`. Where it is left out, it follows the elision of type
   parameters of RFC-0143 rule 3, decided 2026-12-24 for an allocator, with `()` in the place of the global heap.
   Elision of type parameters is RFC-0293's to state for every type; this RFC uses it and adds no rule of its own:

   | Where `Closure<F>` is written | `Env` is |
   |---|---|
   | a field, an element of a field's type, a type definition, the type of a module-level `let` or `static` | `()`: one code pointer |
   | a parameter, including inside its type (`&List<Closure<F>>`) | a fresh inferred parameter, determined by the argument, so the function is generic over the environment |
   | the result | the receiver's `Env` when the receiver's type has one; otherwise the inputs' `Env` when every elided one is the same; `()` when no input has one; an error asking for `Env` when the inputs' differ |
   | a `let` annotation in a body | inferred from the initializer, as every unwritten part of a body's types is |
   | an impl header, `extend<F> Closure<F>` | every `Env` |

   Each parameter's elided `Env` is its own, as each parameter's allocator is. A parameter that must be one code
   pointer, so that its value can be stored without a type parameter, writes `Closure<fun(A): R, ()>`. A
   module-level `let` or `static` has no body to infer from, and its type is part of the module's interface, so it
   reads as a type definition does.

   *Why not the default everywhere.* Rust's `Box<T, A = Global>` means the default in every position, so generic code
   written `fn f<T>(b: Box<T>)` takes only global boxes, and libraries rarely add `A` (RFC-0143 section 9.4). The same
   rule here would make `fun len(g: &Closure<fun(i64): i64>)` reject every callback with state.

   *Presentation.* A diagnostic leaves `Env` out when it is `()`, as a field writes it, except when it prints a
   parameter or the result of a signature, where it writes `()`, so that a printed signature means what it says. The
   spec's prose calls `Closure<F>` with `Env = ()` a **function value with no environment**.
4. **A value type in every position.** `Closure<F, Env>` is a struct type, so it is sized wherever it is written: a
   parameter, a result, a field, an element, a `let`, a type argument. A parameter `g: Closure<fun(i64): i64, (i64,)>`
   is not generic; a parameter with `Env` left out is generic over `Env` only, and every value it accepts is the same
   size as its environment plus one word. RFC-0275 section 8 reads a written function type by its position; that
   reading is unchanged, and `F` is a type argument. The position table gains no row.
5. **Representation.** A value is its environment, laid out as a field of type `Env`, and one code pointer.
   `Closure<F, ()>` is the code pointer alone, one word. The code pointer is never null, so `Option<Closure<fun(A): R>>`
   is one word too, with `None` at the null address.
6. **Facts.** `Closure<F, Env>`'s class is computed per instantiation from its owned fields, as every generic type's
   is (`spec.ownership.ownership-classes.legality-7`). Its owned fields are the environment, a field of type `Env`, and
   the code pointer, which counts as an owned field that is linear when `F` is written `linear` and `Copy` otherwise,
   as `Box<T>`'s target counts as an owned field (`spec.types.box.the-type.legality-2`). So std's `Copy`, `Clone`,
   `Discard`, `Send` and `Sync` hold when `Env` has them and `F` is not `linear`, and `Closure<F, Env>` is linear when
   `Env` is or `F` is written `linear`: `Closure<linear once fun(): ()>` is linear with no fields, as a declared
   `linear` environment is (RFC-0275 section 2), and is then neither `Copy` nor `Discard` (open question 8). It is not `Eq` or `Hash`, whatever
   `Env` is, since its code has no identity to compare (open question 2), so a struct that holds one does not derive them.
7. **Calling.** `Closure<fun(A): R, Env>` implements `Call<.{ .0: A }, R>`, `var` implements `CallMut` and `once`
   implements `CallOnce`, with the implied ones below them (RFC-0161), and the anchor-quantified `for<'s>` form when
   `F` names anchors (RFC-0303). The code receives the environment's address and the arguments: through `&`, `&var`,
   or, for `once`, taking the value from that address. A call is one indirect call. A field is called as
   `(op.apply)(x)`, as for any callable field.
8. **Anchors.** Two kinds stay apart. Anchors in `Env` belong to the captures and are fixed when the value is made:
   `Closure<fun(Request): Response, (&('a) Config,)>` lives no longer than `'a`, as a struct with that field would.
   Anchors of `F` are chosen at each call: `Closure<fun<'s>(&('s) str): i64, (&('a) Config,)>`.
9. **The effect row** is `F`'s. A row left out of `F` has the meaning RFC-0245 gives a function type in a type
   argument, not rule 4b's fresh row parameter, whether `Env` is written or elided: elision makes a parameter generic
   over the state, never over the effects. A callback that performs effects writes them in its type.
10. **Generic over the environment.** Because `Env` is a type argument, code may abstract over the state's shape, by
    writing a parameter or by eliding one:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
struct Handlers<E: Copy> { list: List<Closure<fun(Event): boolean, E>> }   // handlers with state of one shape

fun run(g: Closure<fun(i64): i64>, x: i64) -> i64 { g(x) }   // generic over Env, by elision
run([k] |x: i64| -> i64 { x + k }, 1);                          // Env = (i64,), from the literal
run(inc, 1);                                                    // Env = ()
```

## 2. What converts to it

A value converts to `Closure<F, Env>` at the places where values already convert: bindings with a type, arguments,
returns, `break` values, ascriptions, struct-literal fields, array-literal elements, and the branches that an expected
type reaches (`spec.types.type-inference.legality-4`). The conversion is never inferred without an expected type. These
convert:

1. **A closure literal with a written capture list**, to `Closure<F, Env>` with `Env` the tuple of its fields in the order
   of the list. Each capture gives the type of the field it makes (RFC-0275 section 1): `[x]` the type of `x`, `[&x]`
   and `[&var x]` a reference to it, and `[name = expr]` the type of `expr`. An `Env` that is a type parameter, or
   elided in a parameter, is inferred as that tuple; a written `Env` is compared with it as a struct's field types
   would be, so an anchor in a field may shorten as it does in a struct. The literal's capability is checked as for any
   literal (RFC-0262): a body that needs `var` or `once` does not convert to the bare form, and the `var` or `once`
   form is the slot that permits writes to a by-value capture.
2. **A closure literal with no capture list** converts only to `Closure<F, ()>`, and only when it captures nothing. A
   literal that omits its list and captures `Copy` values by value, as `spec.functions.closures.legality-6` allows, has
   no written order for its fields; converting it to a form with captures is an error that suggests writing the list.
3. **A call with placeholders** (RFC-0314), and **a composition chain** (RFC-0258, spelled `>=>` by RFC-0310), which
   are closure literals with no written list whose captures these RFCs order. For a placeholder call, RFC-0314 section
   2a gives the order: the callee when it is not a declared function, then the receiver, then the written arguments. A
   chain is one closure literal (RFC-0258), and its captures are its stages' captures, stage by stage from left to
   right: a stage that is a declared function captures nothing, a placeholder call captures as above, and any other
   stage captures its value. So `clamp(_, 0, 3)` converts to `Closure<fun(i64): i64, (i64, i64)>`, `inc >=> dbl` to
   `Closure<fun(i64): i64>`, and `op.apply >=> clamp(_, 0, 3)` with `op.apply: Closure<fun(i64): i64>` to
   `Closure<fun(i64): i64, (Closure<fun(i64): i64>, i64, i64)>`.
4. **A value of a named environment** (metel-core#2635) where its constructor is visible, with its fields in the order
   of its declaration. Behind an opaque type (RFC-0252) its fields are not visible and it does not convert, so a
   module keeps its representation private.
5. **A named function**, including an associated function (`Square::grown`) and a local function (RFC-0275 section
   7a), converts to `Closure<F, ()>`. A method is not a value: `Point::norm` for a method with a receiver is `T0003`
   (`spec.functions.associated-functions.legality-1`), and the literal `|p: &Point| -> f64 { p.norm() }`, which
   captures nothing, converts instead. A generic function converts once its type arguments are fixed, from the
   expected type or written: `Closure<fun(i64): i64>` accepts `id`, as `id` with `T = i64`. The type parameters of an
   enclosing `extend` are fixed in the same way as a function's own: `Wrapper::wrap` from `extend<T> Wrapper<T>`
   converts to `Closure<fun(i64): Wrapper<i64>>` with `T = i64` (open question 5). A function generic only over
   anchors converts to a type that quantifies them, compiled once. A generic closure (RFC-0197) converts in the same
   way, once its binder is fixed; a binder left undetermined is an error. A function's default parameter values
   (RFC-0248) are not part of the value: they are dropped, as RFC-0265 rule 7 drops `CallDefaults` when a declaration
   widens to a plain function type, and a call through the value passes every argument.
6. **A value of another `Closure` with the same `Env`**, when the written function types would convert by the widening of
   nested signatures (`spec.functions.callable-types.legality-8`): the qualifiers widen from bare to `var` to `once`,
   and anchors and effect rows widen as they do there. The representation does not change, because the code always
   receives the environment's address (section 1, rule 7).

These do not convert:

- **A literal whose captures have other types, or another order.** `[a, b]` with `a: i64` and `b: boolean` converts to
  `Closure<F, (i64, boolean)>`, not to `Closure<F, (boolean, i64)>`. The list in the type is the list in the literal.
- **A value of a generic parameter** `G: Call<..>`, since nothing gives its fields; a parameter that wants one is
  written `Closure<fun(A): R>` (open question 3).
- **An object** `&fun(..)` or `Box<fun(..)>`: its environment's type is erased.
- **A user type that implements `Call`** (RFC-0161): `Closure`'s fields are std's, and nothing builds one from a
  struct.

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
fun inc(x: i64) -> i64 { x + 1 }
fun id<T>(x: T) -> T { x }

fun main() {
    let a: Closure<fun(i64): i64> := inc;                       // Env inferred: ()
    let b: Closure<fun(i64): i64, ()> := id;                    // id with T = i64
    let c: Closure<fun(i64): i64, ()> := |x: i64| -> i64 { x * 2 };   // no captures
    let k := 3;
    let m := 5;
    let add: Closure<fun(i64): i64, (i64,)> := [k] |x: i64| -> i64 { x + k };
    let mul: Closure<fun(i64): i64, (i64,)> := [m] |x: i64| -> i64 { x * m };
    let pick := if (k > m) { add } else { mul };                // one type: a join by value, Copy
    let d: Closure<fun(i64): i64, ()> := [k] |x: i64| -> i64 { x + k };
    // error: the closure captures `k: i64`, so it has an environment
    //   help: write `Closure<fun(i64): i64, (i64,)>` to keep it, or `Box<fun(i64): i64>` for any closure
    let e: Closure<fun(i64): i64, (i64,)> := |x: i64| -> i64 { x + k };
    // error: the closure captures `k` without a capture list, so its fields have no order
    //   help: write `[k] |x: i64| -> i64 { x + k }`
}

static HANDLERS: Mutex<List<Closure<fun(Event): ()>>> := Mutex::new(List::new());   // a static: Env = ()

fun register(h: Closure<fun(Event): (), ()>) { HANDLERS.lock().push(h); }        // must be one code pointer: written
fun call_twice(h: Closure<fun(i64): i64>) -> i64 { h(h(1)) }                     // a parameter: any Env
fun pick(fast: boolean) -> Closure<fun(i64): i64> { if (fast) { inc } else { id } }   // no input has one: Env = ()
```

A `register` that left `()` out would be generic over `Env`, and its body would fail at the `push`, where the list's
element has none; that error suggests writing `()` in the parameter.

## 3. Beside the other callable types

`Closure<F, Env>` is a sized value that implements a callable aspect, so it meets the rest of the design as any
closure does:

- **As an argument to a parameter written `fun(A): R`**, which is generic (RFC-0275 section 8), it instantiates the
  callee at its `Closure` type, one compiled body for every value of that type.
- **Behind a pointer**, `&Closure<fun(A): R, E>` converts to `&fun(A): R`, and `Box::new(v)` to `Box<fun(A): R>`, by
  packing like any other value that implements the aspect.
- **An object does not convert back**, since its environment's type is erased.
- **A parameter written `copy fun(A): R`** accepts it when its fields are `Copy`.
- **`copy fun(A): R` outside a parameter**, an error by RFC-0275 section 8 rule 4, gains a fix that allocates nothing:
  when the closure's captures are known, the message suggests `Closure<fun(A): R, (E..)>`, which is `Copy` when they
  are, before the `aspect CopyCall` and `Box<Dyn<CopyCall>>` it suggests today.

The types of a callable differ in how much of the closure they erase:

| Erased | Type | Size | Use |
|---|---|---|---|
| nothing | the closure's own type; a named environment (#2635) | the fields | `let f := literal`; a generic parameter `g: fun(A): R` |
| the code | `Closure<fun(A): R, (E..)>` | the fields and one word | a stored, copied callback whose state's shape is known |
| the code, with no state | `Closure<fun(A): R>` in a field, `Closure<fun(A): R, ()>` in a parameter | one word | a function table, a constant |
| the code, with no state, in C's convention | `Extern<fun(A): R>` (section 5) | one word | a C callback |
| the code and the environment's type, within a size | `InlineDyn<Call<..>, N>` (RFC-0274 option D, not proposed) | `N` and one word | a stored closure of any small state |
| the code and the environment | `&fun(A): R`, `Box<fun(A): R>` | a pointer and a table | any closure, borrowed or owned |

## 4. Constants

A module-level `let` may hold a value of `Closure<F, Env>`, or one that contains it, such as an array or a
`copy struct`, when each field is a value a module-level `let` may hold (RFC-0297). Its code is an address known when
the program is linked. A closure literal may initialize it when the binding's type converts it, since the type is then
written and not fixed by uses. At module level a literal has no local bindings to capture, so its fields come from
capture initializers, `[limit = 10] |x: i64| -> boolean { x < limit }` for a `Closure<fun(i64): boolean, (i64,)>`, or
it has none. This amends `spec.functions.closures.legality-37`, which keeps rejecting a module-level `let` that holds a
closure of its own type. Evaluating such a value at compile time, for example to read a table in a `comptime` block,
is RFC-0132's to define; this RFC needs only that the value is a constant.

## 5. The interop boundary

A `Closure`'s code uses Metel's calling convention. A pointer to code that C calls, or that C hands to Metel, needs C's.
It is a **foreign code pointer**, a std lang item of its own (open question 4):

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
@lang::extern_fun
pub struct Extern<F: ~Sized> { .. }   // F names a signature of C types; the field is one code address
```

How a function is declared foreign, which types are C types and how `unsafe` is written stay RFC-0027's (C FFI) and
RFC-0026's, with RFC-0095's reserved `@extern`. This RFC fixes what `Extern<F>` is:

1. **No implicit environment.** C passes a callback's state as a `void*` parameter of the API's choosing, at a position
   the API fixes: glibc's and BSD's `qsort_r` put it in different places. A foreign code pointer is the case with no
   environment, and its user data, if any, is an ordinary parameter of its signature.
2. **The layout.** One code address, never null, so `Option<Extern<F>>` is C's nullable function pointer in one
   word. It is `Copy`, `Discard`, `Send` and `Sync`, and not `Eq` or `Hash`, for the reason of open question 2. `F` is
   a written function type with no qualifier: a foreign function has no receiver kind, no `linear` and no effect row.
3. **C types only.** Its parameters and result are types with a C representation, as RFC-0027 lists them.
4. **No silent change of convention.** A Metel function becomes callable from C only where an `Extern<F>` is
   expected: a named function, or a closure literal that captures nothing, converts to it at the places of section 2,
   and the compiler then emits a shim with C's convention. A foreign function declared with `@extern` converts to it
   with no shim. Unwinding out of the shim aborts the program,
   since C has no unwinding (RFC-0027 section 6).
5. **Calling one runs foreign code.** `Extern<F>` implements no callable aspect, so it is not accepted by a
   `fun(..)` parameter or a `Call` bound, and does not convert to `Closure<F>`, since that would hide it. A call
   `f(x)` of an `Extern` value is an operation of its own, allowed where RFC-0026 allows `unsafe` operations. A
   program that wants a Metel callable writes a closure that makes the call in its `unsafe` block.
6. **State crosses through the binding layer.** RFC-0280's "a closure as a parameter, a function pointer and an
   environment" becomes a generated trampoline with C's convention, `tramp(args.., ud: *void)`, and the address of a
   `Closure<fun(A): R, (&('a) S,)>`'s environment, placed where the API puts its user data. How long C may keep the
   callback decides `'a`: a callback used during the call borrows, one that C stores needs an owned or static
   environment. That is a fact about each API, which the binding tool has and the type does not.

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
@extern(c) fun qsort(base: *void, n: usize, size: usize, cmp: Extern<fun(*void, *void): i32>);

fun cmp_i64(a: *void, b: *void) -> i32 { .. }

unsafe { qsort(p, n, 8, cmp_i64); }            // cmp_i64 converts: the compiler emits a shim with C's convention
let hook: Option<Extern<fun(i64): i64>> := ..;  // C's nullable function pointer, one word
```

Only C's convention is covered. Another, such as Windows' `stdcall`, would be a later defaulted parameter,
`Extern<F, Abi := abi::C>`, with no change to code that leaves it out.

---

## What this changes

| Page | Change |
|---|---|
| `functions/callable-types.md` | A new section "Function values with a typed environment": `Closure<F, Env := ()>`, the elision of `Env`, the facts, calling, the conversions, and the table of section 3. No row is added to the position table |
| `functions/callable-types.md`, `legality-20` | Its error for `copy fun(A): R` outside a parameter suggests `Closure<fun(A): R, (E..)>` when the captures are known |
| `functions/first-class-functions.md`, `legality-2` | A generic function's type parameters include those of its enclosing `extend`, fixed by the same three ways (open question 5) |
| `functions/closures/environments.md` | A literal with a written capture list, a placeholder call, a composition chain and a named environment convert by their fields' types and order (section 2) |
| `functions/closures/capture-semantics.md` | `legality-37` admits a literal converted to an annotated `Closure` at module level |
| `attributes/lang-items.md` | The keys `@lang::closure` and `@lang::extern_fun` |
| `ownership/classes.md`, or `types/closure.md` if the type gets its own page | `Closure`'s code pointer counts as an owned field, linear when `F` is written `linear` (section 1 rule 6) |
| `types/sized.md` | No change: `Closure` is a sized struct, and the conversion is not unsizing |
| the type grammar | No change; a later RFC may add the sugar for a non-empty environment (open question 1) |
| the page RFC-0293 gives the elision of type parameters | Nothing from this RFC: it uses that rule, with `Closure`'s `Env` as one of its cases |

## Tests for the design

- A `copy struct` with a `Closure<fun(..)>` field, copied and called through both copies.
- A module-level array of `Closure<fun(..)>` built from named functions and from capture-free literals.
- Two literals with captures of the same types, different bodies, joined by an `if` and stored in one array.
- A `Closure<F, (&('a) S,)>` that outlives `S`: rejected as a struct with that field would be.
- A `var` form that mutates its own field across calls, and a `once` form that moves its field out.
- Errors: captures of other types or in another order, a literal with an omitted list converted to a non-empty form,
  a capturing literal converted to `Closure<F, ()>`, a generic `F` converted, `copy` or `CallDefaults` in `F`.
- Elision: `Closure<fun(..)>` in a field is one word; as a parameter it accepts a literal with captures and a named
  function, compiled for each; two elided parameters and an elided result with no receiver is an error asking for
  `Env`; a parameter written `Closure<fun(..), ()>` rejects a literal with captures; a `register` that leaves `()` out
  and pushes into a field's list fails in its body with a suggestion.
- A diagnostic prints a field's type as `Closure<fun(..)>` and a parameter's as `Closure<fun(..), ()>`.
- `Wrapper::wrap` from `extend<T> Wrapper<T>` converted with `T` fixed by the expected type, bound polymorphic with a
  bare `let`, and `T0003` where nothing fixes it; `Point::norm` for a method is `T0003`, and a capture-free literal
  calling it converts.
- `Option<Closure<fun(..)>>` is one word, and `Closure<fun(..), (i64,)>` is two (size tests).
- A value passed to a `fun(..)` parameter and to a `&fun(..)` parameter.
- A function generic over `E` in `Closure<fun(i64): i64, E>`, called with literals of two capture shapes.
- `clamp(_, 0, 3)` converted to `Closure<fun(i64): i64, (i64, i64)>`; `inc >=> dbl` to `Closure<fun(i64): i64>`;
  a chain with a stored stage and a placeholder stage by its stages' order; a named environment converted where its
  constructor is visible, and rejected behind an opaque type.
- A named function with default parameter values converted, and called with every argument.
- `Closure<linear once fun(): ()>` is neither `Copy` nor `Discard`, and must be called; `Closure<fun(), (L,)>` with
  a linear `L` is linear, and with `L` a type parameter its class follows the argument.
- `Extern<fun(..)>`: `qsort` with a named comparator; a capturing literal rejected; `Option<Extern<..>>` is one word;
  a call outside `unsafe` rejected; an `Extern` passed to a `fun(..)` parameter rejected; a qualifier or a non-C type
  in `F` rejected.

## Interactions

- **RFC-0143, allocators, and RFC-0293, parameters.** Section 1 rule 3 uses RFC-0143 rule 3's elision of a type
  parameter, which RFC-0293 is to state for every type. Until it does, a program writes `Env`, and every example here
  means the same with it written. RFC-0074's `Rc<T, A := Global>` already writes a default the same way.
- **RFC-0275 alternative 2**, "show the captures in the type", was rejected because a type made of the captures could
  not select the body. That was the closure's own type. Here the value carries its code, so the body is selected at run
  time, as a table selects it for an object.
- **RFC-0275 sections 1 to 4.** `Closure` is one more target an environment converts to, as packing is. Section 4's rule
  holds: two closures meet in one type only at an expected type, since the conversion is never inferred.
- **RFC-0275 section 8.** Its position reading is unchanged, and `F` is a type argument; rule 4's error for `copy fun`
  gains the fix of section 3.
- **RFC-0262, RFC-0273.** The literal's inferred capability is checked against `F`; a capture initializer gives its
  expression's type.
- **RFC-0197, RFC-0198.** A generic closure converts once its binder is fixed (section 2 rule 5). A `let rec` closure
  calls itself through its own code, statically, so erasing the code afterwards changes nothing.
- **RFC-0194, linear closures.** A linear field or a written `linear` makes `Closure` linear (section 1 rule 6), by
  the existing class computation and a field rule of the kind `Box` has; nothing is asked of RFC-0194.
- **RFC-0314, placeholder arguments, and RFC-0258 and RFC-0310, composition.** Section 2 rule 3.
- **RFC-0265, callable defaults, and RFC-0248, default values.** `F` holds no `CallDefaults` (section 1 rule 1), and a
  named function's defaults are dropped when it converts (section 2 rule 5). If RFC-0265 later gives defaults a
  spelling inside `fun(..)`, it is still not legal in `F`; a sized value that keeps its defaults would need a second
  code pointer, and is a later design.
- **RFC-0247, variadic parameters.** A variadic function used as a value is instantiated at the expected type, which
  may be a `Closure`.
- **RFC-0223, keyword arguments.** A call through a `Closure` is positional, as a call through `fun(..)` is.
- **metel-core#2635, named environments.** Section 2 rule 4: a named environment converts where its constructor is
  visible, in the order of its declaration. The two are the nominal and the structural form of one thing, as a struct
  and a tuple are.
- **RFC-0274 option D, inline objects.** `InlineDyn<A, N>` erases the environment's type and bounds its size, and keeps
  a table for size and drop; `Closure` keeps the type and needs no table. It is the next row of section 3's table, and a
  `Closure` packs into it.
- **metel-core#2634, objects of several aspects.** Its main use, a copyable stored callback written
  `Dyn<Call<..> + Copy>`, is a `Closure` whose fields are `Copy`, sized and with no object. What remains is the case whose
  captures differ in type.
- **RFC-0301, `&own`.** `&own once fun(A): R` takes an unsized closure that the caller stores;
  `Closure<once fun(A): R, (E..)>` is an owned value with its state inline. The `once` form's code takes its field from
  an address, the shape `&own` names; nothing here depends on it.
- **RFC-0252, opaque types.** `-> fun(A): R` hides the closure entirely; `Closure` exposes the state's shape so that the
  value can be stored. A library that wants both writes an opaque type over a `Closure`:
  `pub type Adder := opaque Closure<fun(i64): i64, (i64,)>`.
- **RFC-0303, anchor-generic callables.** Section 1 rule 8.
- **RFC-0245, effect rows.** Section 1 rule 9.
- **RFC-0003, `Send` and `Sync`**, which RFC-0275 section 8 checks on the concrete environment, follow from `Env`, which
  stays visible.
- **RFC-0132, comptime**, **RFC-0297, module-level values**, and **RFC-0145, `static`.** Section 4 needs only that the
  value is a constant; a mutable table is a `static` holding a cell of `Closure` values.
- **RFC-0027, C FFI, and RFC-0280, Rust bindings.** Section 5: `Extern<F>`, the rules for a foreign code pointer,
  and the trampoline that carries a closure's environment as user data. RFC-0027 keeps foreign declarations and the
  list of C types.
- **RFC-0026, `unsafe`.** Calling a foreign code pointer is under it (section 5 rule 5).
- **RFC-0232.** Its alias `Fun<Args, Ret>` for the erased callable is withdrawn (open question 6), so the name is not
  used for two types.

## Alternatives considered

1. **A std type for the empty case only, `FnPtr<fun(A): R>`** (the first draft). It covers the empty environment and
   nothing else: a callback with any state still needs a type parameter or a `Box`, and the C callback with user data
   needs a second design. It is a type of its own for one point of a range that one rule covers.
2. **A primitive form, with no std type** (the first revision of this draft). The form then needs its own rules for
   its facts and size, and a row in RFC-0275's position table, and code cannot be generic over the environment, since
   a capture list has no place for a type variable.
3. **Capture-list sugar as the only spelling, `[E1, ..] fun(A): R`** (the second revision). The empty case, the
   commonest, then reads `[] fun(A): R`, with brackets that look like noise on what reads as the base form. With `Env`
   defaulted, the empty case needs no brackets; sugar for a non-empty environment stays open (open question 1).
4. **A second head word** for the empty case or for the whole family: `fn`, `proc`, `code`, `func`, or a qualifier
   such as `thin`, `static` or `*`. `fn` beside `fun` repeats Rust's `fn` and `Fn`, which its book has to warn about and
   whose RFC 114 already named as a risk. Words for the representation did not last where they were tried: Mojo moved
   from `capturing` to `unified` to `thin` in about a year, with a proposal since to write `{}` instead, and Swift's
   `@convention(thin)` "was never intended for human consumption"; Rust's `fn@`, `fn~` and `proc` were removed for
   traits and a struct. A qualifier also makes one word change the type's size.
5. **Bare `fun(A): R` as the function value by value**, keeping its meaning as a parameter, a result and behind a
   pointer. A fourth positional meaning would make a parameter and a field written alike hold different things, and a
   type argument would need its kind to decide which.
6. **The default meaning the default in every position**, as Rust's defaulted type parameters do. Section 1 rule 3
   gives the cost: a parameter that leaves `Env` out would accept no callback with state.
7. **`Closure<Args, R, Env>`, with the arguments and the result as separate parameters**, matching `Call<Args, R>`. A
   function type carries more than its arguments and result: its qualifiers, its anchor parameters and its effect row.
   Separate parameters would need a capability parameter, a way to quantify anchors over the arguments, and a row
   parameter; a written function type as the first argument already has all three.
8. **Captures named in the type**, `Closure<F, .{ lo: i64 }>`, as a record. The names would be part of the type, so
   renaming a local would break a caller; a tuple by position matches the literal's own list and its order.
9. **A sized `Dyn` for hidden types with no fields.** It reaches one word only by collapsing a one-entry table into the
   code pointer, it decides "no state" from a layout rather than from the capture list, and it covers no closure with
   state.
10. **A static reference, `&'static fun(A): R`**, with named functions and capture-free literals promoted to constants.
    Metel has no static anchor (RFC-0145 keeps borrows of a `static` local), it costs two words and a double
    indirection per call, and it gives no C function pointer. It is worth having for other reasons and does not
    conflict.
11. **Inline objects only.** They cover closures of different captures too, but bring a size limit into the type and
    are a larger design; section 3 places them as the next row.
12. **Nothing.** The uses of the motivation stay awkward, and RFC-0280 defines its own pointer type anyway.

## Prior art

The report `reports/rfc-0318-prior-art-2026-12-31/` (metel-docs-internal) covers about 25 languages and their users'
feedback. In short:

- **Languages mark the code pointer, and leave the closure plain.** The mark is a pointer sigil (C, Zig's `*const fn`,
  C#'s `delegate*<A, R>`), a calling-convention attribute (Swift's `@convention(c)`, Nim's pragmas, Odin's
  `proc "c"`, Vala's `has_target = false`), a library type (Haskell's `FunPtr`, Kotlin/Native's `CFunction`), or, in
  Rust, a keyword against a trait: `fn(A) -> B`, a sized, `Copy`, non-null pointer, against `Fn`. Where the plain
  function type is a closure, as Metel's is, the code pointer is a library type or appears only at the C boundary.
- **The environment in the type.** Hylo has Metel's three cases in its grammar: `thin (A) -> R` with no environment,
  `[E] (A) -> R` with a typed one, and `(A) -> R` with an erased one, where a typed environment converts to the erased
  one. Noir writes `fn[Env](A) -> R`, and generic code writes `fn[Env]` to accept both. Effekt writes a boxed
  function's captures as a set, `() => Unit at {exc}`, so having none is `at {}`. This RFC keeps Hylo's three cases and
  Effekt's "none is the zero of the general form", without a word or a bracket: `Env` is a type argument with a default.
- **Removing kinds for a library.** Rust began with closure kinds, `fn@`, `fn~`, `fn&`, `block` and `proc`, and RFC 114
  replaced them with unnameable closure types and the `Fn` traits, since a closure is "simply a convenient way to
  generate a struct that implements a suitable `Fn` trait". `Closure` is that struct, written out.
- **What users complained about.** A "pointer" type with no visible indirection and no lifetime (Rust threads of 2015,
  2020 and 2024, the last after a soundness bug with unloaded libraries); spellings that differ by little (`fn` and
  `Fn`; Zig's `fn` body type beside `*const fn`); the empty case behaving as a kind of its own rather than a closure
  with no context (D's `function` and `delegate`, which do not convert, and a 2025 proposal to unify them; Nim's
  convention mismatches); and implementer words (`thin`). A type argument leaves room for an anchor on code that can
  be unloaded, as a later parameter, which a keyword would not.
- **Equality.** rustc warns on comparing two `fn` pointers, since addresses are not unique
  (`unpredictable_function_pointer_comparisons`; `std::ptr::fn_addr_eq` compares on purpose), and Go compares
  function values only to `nil` (open question 2).

Languages with a collector, Go, OCaml, Haskell and Java, make every function value a pointer to a closure, so copying
one is copying a pointer and no form with no state is needed.

## Open questions

1. ~~**Capture-list sugar for a non-empty environment.**~~ Deferred 2027-01-01 (language owner) to a later RFC. The
   rules of this RFC are written for `Closure<F, Env := ()>`, and its empty case needs no brackets.
   - **Why it can wait.** Neither position is a program today: the type grammar never writes a type after another,
     so `[i64] fun(..)` is a parse error, and `fun` is always followed by `(`; closure parameters are identifiers, not
     patterns, so `|[k] x|` meets no array pattern. The sugar would expand as an alias does, so no rule here depends
     on it, and it never meets elision, since a non-empty list writes `Env`. B′'s rewrite of capture lists grows with
     the fixtures and stays mechanical before B1.
   - **The syntax it keeps.** Until that RFC, no other proposal takes `[` TypeList `]` before a function type's
     qualifiers or `fun` in a type, `fun[` after the keyword, or `[` right after a closure's opening `|`, without
     stating what it leaves for this sugar.

   The text below records the design for that RFC. A sugar would give the case with state a
   form that mirrors the literal's own capture list: `[E1, .., En] q fun(A): R` for
   `Closure<q fun(A): R, (E1, .., En)>`, with at least one type in the list, so `[] fun(..)` is never written and the
   empty case has one spelling. It would be expanded before a type is read by its position, as an alias is, and a
   diagnostic would print a `Closure` whose `Env` is a non-empty tuple in it.
   - **For it.** `[i64] fun(i64): boolean` is shorter than `Closure<fun(i64): boolean, (i64,)>`, and reads as the
     literal that makes it, `[lo] |x: i64| -> boolean { .. }`. Hylo writes a typed environment the same way,
     `[E] (A) -> R`.
   - **Against it.** It is a second spelling of a type the struct already spells, and it splits the family: the
     struct for no state, brackets for state. It cannot express elision, since a list either names its types or is
     empty, so code generic over the environment still writes the struct. Each position for it costs something, below.
   - **A, the list before the type.** The literal is unchanged, `[k] var |x: i64| -> i64 { .. }`, and the type is
     `[i64] var fun(i64): i64`: the list comes first in both. In a type position `[i64]` is also a slice type, so the
     form is told apart by the token after `]`, as an expression already tells a capture list from an array literal:
     `ClosureExpression` is tried before `ArrayLiteral`, so `[k] || { .. }` is a closure. The grammar would try the
     closure type before `BracketArrayType` in the same way, and a type error that involves a one-field form would
     print its expansion as a note. Nothing is migrated; both overlaps stay.
   - **B′, the list after the opening token.** The type is `var fun[i64](i64): i64`, and the literal moves its list
     inside the pipes, `var |[k] x: i64| -> i64 { .. }`, as Swift writes `{ [weak self] x in .. }`. One rule covers
     both: qualifiers, the opening token (`|` or `fun`), the capture list, the parameters. A closure with captures and
     no parameters is `|[k]| { .. }`, and a closure with no captures is unchanged. Neither position overlaps anything:
     `fun[` is never another type, and `[` inside the pipes is never an array, so the expression rule above goes
     away. The literal with both captures and parameters is busier, and the capture lists of the fixtures and the
     spec (about 440) are rewritten, a change of spelling to RFC-0050. With anchors the list stays right after `fun`:
     `fun[&('a) S]<'s>(&('s) str): i64`.
   - **No sugar.** The type grammar is unchanged, and the struct is the only spelling.

   Option B, `fun[E](A): R` with the literal unchanged, removes the overlap in types but gives up the mirror between
   the literal and its type, which is the reason for the sugar. Leading the literal with `fun` was considered and set
   aside: closure literals keep their pipes and take no keyword.
2. ~~**Equality.**~~ Answered 2026-12-31 (language owner): no `Eq` and no `Hash`, for any `Env`. The address of a
   function is not a stable identity: identical functions may be merged, one function may have several addresses
   across units, and inlining removes it, so an `==` would give answers that change with optimization. Rust warns on
   comparing `fn` pointers for this reason, and Go compares function values only to `nil`. A function that compares
   code addresses on purpose, as Rust's `fn_addr_eq` does, is not part of this RFC and can be proposed on its own.
3. ~~**A bound for generic closures.**~~ Answered 2026-12-31 (language owner): no bound in this RFC. A bound such as
   `G: Call<..> + Stateless` would let generic code convert a `G` it received as a type parameter to
   `Closure<fun(A): R>`.
   - **The workaround covers most uses.** An API that stores callbacks with no state takes
     `h: Closure<fun(A): R, ()>`, and the conversion happens at the call site, where the literal or the named function
     is visible. Inside generic code a stateless `G` is already better than a code pointer: it takes no bytes and is
     called directly. The bound would help only generic code that erases a `G` into a table that is not generic, which
     Rust, with no such bound, also leaves to a `fn`-pointer parameter.
   - **Conditions for a later proposal.** The one-word value holds no environment, so the conversion's code makes a
     value of `G` from nothing at each call. That is sound only when a value of `G` means nothing beyond its type, so
     the aspect must be provided by the compiler alone, as RFC-0275 section 2's facts are, and only for closure
     environments that capture nothing and for the types of named functions (RFC-0275 section 3). It must never hold
     for a written type with no fields, which may be a token or a brand (RFC-0290) that this would forge, nor for a
     `linear` environment, which this would duplicate. It is decided from the capture list, never from a layout, so
     that `[x]` with `x: T` does not change at `T = ()`. C++ restricts its test, `std::is_convertible_v<F, R(*)(A)>`,
     to lambda types in the same way.
   - **The extension it would grow into** is a bound that gives the environment's type, such as `G: Call<..> +
     Env<(i64,)>`, converting to `Closure<fun(A): R, (i64,)>` by copying the fields; `Stateless` would be `Env<()>`.
     It exposes a closure's field types to generic code and fixes an environment's layout as the tuple of its
     captures, so it is left until a use needs it.
4. ~~**The spelling of the foreign calling convention.**~~ Answered 2027-01-01 (language owner): a std lang item,
   `Extern<fun(..)>` (section 5), settled here rather than left to RFC-0027, which has no design for callbacks. The
   other candidate, a qualifier inside `F`, `Closure<extern(c) fun(..)>`, needed four exceptions inside `Closure`: a
   qualifier legal only in its `F`, only with `Env = ()`, a `Call` implementation that is `unsafe` for one `F` and safe
   for the others, and a carve-out from section 2 rule 6 so that the two do not widen into each other. It also needs a
   qualifier, or an attribute, inside a type, where RFC-0095 places attributes only on declarations. The languages
   that put the convention in the type, Rust, C#, Zig and D, are those whose plain function type is a code pointer;
   Metel's is a closure, and its code pointer is itself a std struct, so the choice is between two lang items. Among
   languages whose plain function type is a closure, Kotlin/Native (`CPointer<CFunction<..>>`), Haskell (`FunPtr`),
   Java (upcall stubs), Julia and Python's ctypes use a separate type; Swift's `@convention(c)` is the exception.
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
   The empty case is the closure with no context, as D's 2025 proposal and Rust's RFC 114 describe a function pointer,
   and it is written `Closure<fun(A): R>`, with `()` left out. A std alias for it, such as `FunPtr<F>`, is not added:
   it would be a second spelling of one type. RFC-0232's `Fun<Args, Ret>`, an alias of the erased callable that the
   spec never defined, is withdrawn on the same day as a second spelling of `fun(A): R`.
7. ~~**`var` and `once` with no environment.**~~ Answered 2026-12-31 (language owner): legal, with a lint for later.
   `Closure<var fun(A): R, ()>` and `Closure<once fun(A): R, ()>` hold no value that `Closure<fun(A): R, ()>` does
   not, since it widens to both (section 2 rule 6) and a literal with no captures never needs either; they only take
   abilities from the holder. They stay legal because generic code reaches them, `Closure<once fun(), E>` at `E = ()`,
   and an error there would break the rule that `Closure`'s facts are a struct's; because
   `Closure<linear once fun(): ()>` gives `once` its meaning, an obligation with no fields (RFC-0275 section 2); and
   because a ban would be a local exception to one rule for qualifiers. When Metel has lints (`@warn` and `@allow` are
   reserved, RFC-0095), a lint suggests the bare form where the program writes `var` or `once` without `linear` and its
   `Env` is `()`, written or by default in a field; never on a `Closure<.., E>` instantiated at `()`, whose author
   wrote `E`, nor on an elided parameter, which is generic.
8. ~~**Linearity of a generic struct.**~~ Answered 2027-01-01 (language owner). The `Env` half was already answered:
   "a generic type's class is computed per instantiation from its owned fields"
   (`spec.ownership.ownership-classes.legality-7`), so `Closure<F, Env>` is linear exactly when `Env` is, with no rule
   from RFC-0194. The `F` half is a field rule of the kind `Box` has, whose target "counts as an owned field"
   (`spec.types.box.the-type.legality-2`): the code pointer counts as an owned field, linear when `F` is written
   `linear` and `Copy` otherwise (section 1 rule 6). The class then follows from the ordinary computation.

---

## Decision

**Outcome:** *(pending)*
