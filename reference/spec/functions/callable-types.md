---
sidebar_position: 3.5
---

# Callable types

> **Planned for v0.17.0 (RFC-0232).** A written function type is the erased `Callable` below. Today it is a separate type former with three qualifier axes.

A written function type is not a type former of its own. `fun(A, B): R` is the erased callable
`dyn Callable<.{ .0: A, .1: B }, R>` together with marker aspects that say what the callable may do. The
qualifiers `once`, `var` and `copy` are those markers:

<!-- doc-example: skip reason="pending -- a written function type is not yet the erased Callable" -->
```metel
fun(i64): i64          // dyn Callable<.{ .0: i64 }, i64> + CallMany + CallShared
once fun(i64): i64     // dyn Callable<.{ .0: i64 }, i64>
var fun(i64): i64      // dyn Callable<.{ .0: i64 }, i64> + CallMany
copy fun(i64): i64     // the first form, plus Copy
```

The parameters are one record, the row of the call's argument labels, so a function of any arity is one
generic impl over a row binder. The return type is the second type argument. A closure literal has its own
anonymous environment type, which implements `Callable` and earns its markers from its body.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.functions.callable-types.legality-1}

`fun(P₀, …, Pₙ): R` with qualifiers `Q` is `dyn Callable<.{ .0: P₀, …, .n: Pₙ }, R>` with the markers of `Q`:
the bare form has `CallMany + CallShared`; `once` has none; `var` has `CallMany`; `once var` has none (a
once, mutating call takes `var self`); `copy` adds `Copy` to the markers of the form it qualifies. A qualifier is
a marker, so a misused qualifier is a diagnostic about a missing marker.

> **Planned for v0.17.0 (RFC-0232).** The written type is the erased callable.

##### Legality Rule {#spec.functions.callable-types.legality-2}

The parameter list of a callable type is a record. A function with keyword parameters has a row with those labels, and
a function with positional parameters has integer labels. The call `f(a, b)` is `Callable::call` with the row
`.{ .0 = a, .1 = b }`. The return type is the second argument of `Callable`.

> **Planned for v0.17.0 (RFC-0232).** Calls are `Callable::call` over the argument row.

##### Legality Rule {#spec.functions.callable-types.legality-3}

An impl or a bound over every function type is written over a row binder, with no variadic pack and no impl
per arity:

<!-- doc-example: skip reason="pending -- Callable and the any-arity impls are not implemented" -->
```metel
extend<..Args, Ret> dyn Callable<Args, Ret> + Copy: Clone;
fun call_twice<..Args, Ret>(f: dyn Callable<Args, Ret> + CallMany, a: .{ Args }) -> .{ .0: Ret, .1: Ret } { .. }
```

> **Planned for v0.17.0 (RFC-0232).** The any-arity impls land with the `Callable` aspect.

##### Legality Rule {#spec.functions.callable-types.legality-4}

A closure literal has a distinct, unnameable environment type. Owned captures are fields in capture-list order, a
shared or exclusive capture is a reference field, and a mutating closure holds its in-call guard. The compiler
writes its `Callable` impl with the receiver chosen by the body (`self` when the body consumes a capture, `&var self`
when it mutates one, `&self` otherwise). The markers follow from that receiver. The environment is `Copy` and
`Clone` when every captured field is, exactly as a struct that derives them, and a `[&var x]` capture makes it
neither. `Send` and `Sync` follow from the fields the same way. A named function is the same with no fields:
unit-like, `Copy`, and `Callable` with the markers of a pure call.

> **Planned for v0.17.0 (RFC-0232).** Closure environments are types with a `Callable` impl.

##### Legality Rule {#spec.functions.callable-types.legality-5}

A value of an environment type is stored in a slot of a written function type by the ordinary `dyn` coercion. A
generic parameter `F: Callable<Args, Ret> + CallMany` keeps the environment type, so a generic function that takes a
closure and returns it keeps the closure's `Copy` by the rule for a type parameter.

> **Planned for v0.17.0 (RFC-0232).** Environment types flow through generic parameters.

##### Legality Rule {#spec.functions.callable-types.legality-6}

`dyn Callable<A, R> + M` coerces to `dyn Callable<A, R> + M'` when `M` contains every marker in `M'`. Dropping
markers from the same signature preserves the payload and the evidence still required. Widening preserves any
linear use obligation: a linear callable never widens to a type whose caller may discard it, so `linear fun(): ()`
does not widen to `once fun(): ()`.

> **Planned for v0.17.0 (RFC-0232).** Widening is a marker-subset check.

##### Legality Rule {#spec.functions.callable-types.legality-7}

`Copy` is satisfiable on an erased callable when the hidden environment is `Copy`; the evidence is retained with
the value, and copying the callable copies its environment. Copies of owned mutable captures hold independent
state, and copies of shared references still refer to the same external values. A bare written function type
promises `CallMany` and `CallShared` and no `Copy`. A bare `dyn Callable<Args, Ret>` promises at most one call,
exclusive access, and no `Copy`.

> **Planned for v0.17.0 (RFC-0232).** `Copy` evidence is retained on the erased form.

##### Legality Rule {#spec.functions.callable-types.legality-8}

A callable type nested in another callable type's signature widens with contravariant parameters and covariant
results. A returned callable widens in the direction of the outer conversion, and a callable parameter widens in
the reverse direction, from the type the receiving context supplies to the type the original callable accepts. Below
the first function level the markers match exactly until this conversion is implemented. A conversion is accepted
only when every erased callable that is `CallMany` carries the by-value call entry, or when a widened value is
called through an adapter.

> **Planned for v0.17.0 (RFC-0232).** Nested widening waits on the representation check.

</details>
