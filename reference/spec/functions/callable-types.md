---
sidebar_position: 3.5
---

# Callable types

> **Planned for v0.17.0 (RFC-0232).** A written function type is an erased callable object. Today it is a separate type former with three qualifier axes.

A written function type is not a type former of its own. [`fun(A, B): R` is an erased callable
object](#spec.functions.callable-types.legality-1) over the aspect that says how the value may be called:

<!-- doc-example: skip reason="pending -- a written function type is not yet a callable object" -->
```metel
fun(i64): i64          // dyn Call<.{ .0: i64 }, i64>
var fun(i64): i64      // dyn CallMut<.{ .0: i64 }, i64>
once fun(i64): i64     // dyn CallOnce<.{ .0: i64 }, i64>
copy fun(i64): i64     // dyn Call<.{ .0: i64 }, i64> + Copy
```

The [parameters are one record](#spec.functions.callable-types.legality-2), so [a bound over every arity is written once](#spec.functions.callable-types.legality-3) per object. A
[closure literal has a written function type](#spec.functions.callable-types.legality-4), and [a user callable is stored in one](#spec.functions.callable-types.legality-5). An
[exclusive borrow of a callable object refers to a slot of that type](#spec.functions.callable-types.legality-10). Objects
[widen to weaker ones](#spec.functions.callable-types.legality-6) and, [with `Copy`, can be copied](#spec.functions.callable-types.legality-7). [Nested signatures widen](#spec.functions.callable-types.legality-8) by variance.
[Calling a `once` object consumes it](#spec.functions.callable-types.legality-9).

> **Gap** GAP-FUNCTIONS-008

> **Gap** GAP-FUNCTIONS-009

> **Gap** GAP-FUNCTIONS-010

> **Gap** GAP-FUNCTIONS-011

> **Gap** GAP-FUNCTIONS-012

> **Gap** GAP-FUNCTIONS-013

> **Gap** GAP-FUNCTIONS-014

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.functions.callable-types.legality-1}

`fun(P₀, …, Pₙ): R` is `dyn A<.{ .0: P₀, …, .n: Pₙ }, R>`, where `A` is `Call` for the bare form, `CallMut` for
`var`, and `CallOnce` for `once` and `once var`. `copy` adds `+ Copy`. `Call` requires `CallMut` at the same
arguments, and `CallMut` requires `CallOnce`. A misused qualifier is a diagnostic about a missing aspect.

> **Planned for v0.17.0 (RFC-0232).** The written type is the erased callable.

##### Legality Rule {#spec.functions.callable-types.legality-2}

The parameter list of a callable type is a record with integer labels, whether or not the function's parameters can be
passed by keyword. A call through a callable value is positional. The call `f(a, b)` passes the row
`.{ .0 = a, .1 = b }`. The return type is the second argument of the callable aspect.

> **Planned for v0.17.0 (RFC-0232).** Calls pass the argument row.

##### Legality Rule {#spec.functions.callable-types.legality-3}

A bound over every function type of one form is written over a row binder, with no variadic pack and no bound per
arity:

```metel
fun call_twice<..Args, Ret>(f: &var dyn CallMut<Args, Ret>, a: .{ Args }, b: .{ Args }) -> .{ .0: Ret, .1: Ret } { .. }
```

> **Planned for v0.17.0 (RFC-0232).** Row-generic callable bounds land with the callable aspects.

##### Legality Rule {#spec.functions.callable-types.legality-4}

A closure literal's type is the written function type its qualifiers name, and its body and captures are checked
against them: `once` gives `CallOnce`, otherwise `var` gives `CallMut`, otherwise `Call`. A closure that captures
`[&var x]` is `var` or `once` whatever its body does. A named function used as a value has the written type of its
signature. Each written type implements its aspect and the ones that aspect requires. `Copy` follows the rules for
function values.

> **Planned for v0.17.0 (RFC-0232).** Written function types implement the callable aspects.

##### Legality Rule {#spec.functions.callable-types.legality-5}

A value of a user type that implements a callable aspect is stored in a slot of a written function type by the
ordinary `dyn` coercion. A generic parameter `F: CallMut<Args, Ret>` keeps the argument's type.

> **Planned for v0.17.0 (RFC-0232).** User types implement the callable aspects.

##### Legality Rule {#spec.functions.callable-types.legality-6}

A callable object widens by upcasting from `Call` to `CallMut` to `CallOnce` at the same signature, and by dropping
`Copy`. An owned value and a shared reference widen; `&var` is invariant. No other object converts to another
object. Widening preserves any linear use obligation: a linear callable never widens to a type whose caller may
discard it, so `linear fun(): ()` does not widen to `once fun(): ()`.

> **Planned for v0.17.0 (RFC-0232).** Widening is an upcast.

> **Pending** metel-core#2339: a generic type argument widens a function's call capability even
> where the type takes that argument as a function parameter, so a `once` function can be called
> twice (RFC-0232).

##### Legality Rule {#spec.functions.callable-types.legality-7}

A callable object may add `+ Copy`, and no other aspect may be added to an object this way. Only a `Copy` value
coerces to it. The object satisfies `Copy` and `Clone`, and copying or cloning it copies the hidden value. Copies of
owned mutable captures hold independent state, and copies of shared references still refer to the same external
values. A bare written function type is `Call` and promises no `Copy`.

> **Planned for v0.17.0 (RFC-0232).** `Copy` evidence is retained on the erased form.

##### Legality Rule {#spec.functions.callable-types.legality-8}

A callable type nested in another callable type's signature widens with contravariant parameters and covariant
results. A returned callable widens in the direction of the outer conversion, and a callable parameter widens in
the reverse direction, from the type the receiving context supplies to the type the original callable accepts. Below
the first function level the types match exactly until this conversion is implemented. A conversion is accepted
only when it needs no change of representation, or when a widened value is called through an adapter.

> **Planned for v0.17.0 (RFC-0232).** Nested widening waits on the representation check.

##### Legality Rule {#spec.functions.callable-types.legality-9}

The by-value receiver of `call_once` does not prevent object safety, an exception for this method to
[the receiver rule of aspect objects](../declarations/aspects/dyn-aspect.md#spec.declarations.aspects.dyn-aspect.legality-2).
`call_once` is reachable only on an owned object, and a call through it consumes the object.

> **Planned for v0.17.0 (RFC-0232).** An owned `once` object is called by value.

##### Legality Rule {#spec.functions.callable-types.legality-10}

A borrow of a value of another type does not coerce to `&var` of a callable object; the value coerces by value or
behind `&`. An `&var` of a callable object refers to a slot of that type, and assigning through it replaces the
callable. This is an exception to
[the rules for an exclusive erased borrow](../declarations/aspects/dyn-aspect.md#spec.declarations.aspects.dyn-aspect.legality-6).

> **Planned for v0.17.0 (RFC-0232).** Exclusive borrows of callable objects.

</details>

---

## The callable aspects

A value is callable when its type implements one of [three aspects, one per
receiver](#spec.functions.callable-types.legality-11). [A user type writes each level it
supports](#spec.functions.callable-types.legality-12), [a call uses the strongest one
known](#spec.functions.callable-types.legality-13), and [they are ordinary
bounds](#spec.functions.callable-types.legality-14).

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.functions.callable-types.legality-11}

`std::core` declares three aspects, each with the argument row as one parameter and the return type as another:

```metel
aspect CallOnce<..Args, Ret> { fun call_once(self, args: .{ Args }) -> Ret; }
aspect CallMut<..Args, Ret> requires CallOnce<Args, Ret> { fun call_mut(&var self, args: .{ Args }) -> Ret; }
aspect Call<..Args, Ret> requires CallMut<Args, Ret> { fun call(&self, args: .{ Args }) -> Ret; }
```

<!-- rfc.py:last_reviewed 6c9e0df9 -->

##### Legality Rule {#spec.functions.callable-types.legality-12}

A user type becomes callable by implementing these aspects, writing an implementation of each level it supports. The
compiler writes none of them for a user type. A type may implement an aspect at more than one signature.

<!-- rfc.py:last_reviewed 6c9e0df9 -->

##### Legality Rule {#spec.functions.callable-types.legality-13}

A call `e(args)` uses the strongest of the three aspects known for `e` at the call. Through `Call` it borrows `e`
shared, and may reach it through `&`. Through `CallMut` it borrows `e` exclusively, by
[the rule for a `var` closure](closures/capture-semantics.md#spec.functions.closures.legality-10). Through `CallOnce` it moves `e`.

The arguments are evaluated left to right and each is checked against its position in the row, before the row is formed.
An `&var` argument is reborrowed there, as for a parameter of that type. If the implementations or bounds known for `e`
have more than one signature, the call is ambiguous (`T0013`).

> **Pending** metel-core#2136 a call `e(args)` does not go through the callable aspects (RFC-0161) yet.

##### Legality Rule {#spec.functions.callable-types.legality-14}

A callable bound is an ordinary aspect bound. `F: Call<A, R>` proves `F: CallMut<A, R>` and `F: CallOnce<A, R>`, and a
generic `F` keeps the argument's type and its other aspects. The row and the result are aspect arguments and are
determined as for any aspect: a result type named only in a bound and a return type is unresolved without an annotation
(`T0002`). An argument named only in bounds still has to agree, across the bounds of a call, with the instance of a type
that has only one (`T0012`).

A written function type implements the aspects its qualifiers allow, at the record of its parameters under integer
labels and its result: `fun` all three, `var fun` `CallMut` and `CallOnce`, and the `once` forms only `CallOnce`. So the
values of closure literals and named functions satisfy callable bounds, and a bounded parameter calls them by the
aspect's method, and `f(x)` calls a value of a written function type.

> **Pending** metel-core#2333 `call`, `call_mut` and `call_once` cannot yet be called directly on a value of a written
> function type.

> **Pending** metel-core#2331 a blanket implementation conditional on a callable aspect does not apply to a function
> value.

> **Pending** metel-core#2327 an argument named only in bounds is not checked against a generic or conditional
> implementation.

<!-- rfc.py:last_reviewed 7cfe60e3 -->

</details>
