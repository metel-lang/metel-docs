---
sidebar_position: 3.5
---

# Callable types and defaults

## Callable types

> **Planned for v0.17.0 (RFC-0232).** A written function type is the erased `Callable` below. Today it is a separate type former with three qualifier axes.

A written function type is not a type former of its own. [`fun(A, B): R` is the erased callable
`dyn Callable<.{ .0: A, .1: B }, R>`](#spec.functions.callable-types.legality-1) together with marker aspects that
say what the callable may do. The qualifiers `once`, `var` and `copy` are those markers:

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

## Callable defaults

> **Planned for v0.17.0 (RFC-0265).** A callable can guarantee that trailing argument slots support omission. Today a default belongs only to a declaration called directly.

A callable type can guarantee that some of its argument slots support omission. [The guarantee is the aspect
`CallDefaults<Slots>`](#spec.functions.callable-defaults.legality-1), which refines `Callable<Args, Ret>` on the same value or the same erased type. `Slots` is a
row that names the defaultable slots and their types. The callable value supplies the computations that fill them,
and two callable values of one type may compute different defaults. A final bare `..` in a call requests the
defaults.

<!-- doc-example: skip reason="pending -- CallDefaults is not implemented" -->
```metel
type Dial = dyn Callable<.{ .0: String, .1: i64, .2: boolean }, Conn>
          + CallDefaults<.{ .1: i64, .2: boolean }>
          + CallMany + CallShared;

fun local(host: String, port: i64 = 15432, tls: boolean = false) -> Conn { connect(host, port, tls) }
fun prod(host: String, port: i64 = 5432, tls: boolean = true) -> Conn { connect(host, port, tls) }

let dial: Dial := if (dev) { local } else { prod };
dial("db", ..);             // the selected callable's port and TLS defaults
dial("db", 6100, ..);       // 6100 plus the selected TLS default
dial("db", 6100, false);    // the full entry point
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.functions.callable-defaults.legality-1}

`CallDefaults<..Args, Ret, ..Slots>` refines `Callable<Args, Ret>`. Its labels are labels of `Args`, each at the
same type it has in `Args`, which is the row-subset bound `Args: .{ Slots, .. }`, checked wherever the aspect is
named or implemented. `Slots` is a trailing suffix of the positional labels of `Args`. `Slots` states nothing about
the values or how they are computed. A type with no `CallDefaults` bound promises nothing about omission, so a plain
`fun(P…): R` has no defaults.

> **Planned for v0.17.0 (RFC-0265).** The aspect and its slot rules.

##### Legality Rule {#spec.functions.callable-defaults.legality-2}

A named function, method or associated function with declared defaults implements `CallDefaults<Slots>` for every
`Slots` that is a trailing suffix of its parameters all of which have defaults, and the compiler writes the impl. A
closure literal and a user-written type get no impl.

> **Planned for v0.17.0 (RFC-0265).** Declarations provide the impls.

##### Legality Rule {#spec.functions.callable-defaults.legality-3}

A call through a callable value whose final argument is a bare `..` requires `CallDefaults<Slots>` evidence for the
callee. Positional arguments bind in order, and every unbound slot must be in `Slots`. A call without `..` binds
every slot and uses the full `Callable` entry. A generic caller must have the aspect in its bound before it omits an
argument: with a `Callable` bound alone, `f(x, ..)` is an error that names the bound to add. A missing required
argument is diagnosed at the call site.

> **Planned for v0.17.0 (RFC-0265).** Omission through a callable value needs the aspect.

##### Legality Rule {#spec.functions.callable-defaults.legality-4}

The completion entry of `CallDefaults<Slots>` takes the full argument row with each slot in `Slots` wrapped in
`Option`: `Some(value)` for an explicit argument and `None` for an omitted one. For `Args = .{ .0: String, .1: i64,
.2: boolean }` and `Slots = .{ .1: i64, .2: boolean }` the input is `.{ .0: String, .1: Option<i64>, .2: Option<boolean> }`.
A slot whose own type is `Option<T>` takes `Option<Option<T>>`: an explicit `Option::None` is wrapped in `Some` and
passes through as data, and an outer `None` requests the default. Lowering may represent the row with presence bits.

> **Planned for v0.17.0 (RFC-0265).** The completion row.

##### Legality Rule {#spec.functions.callable-defaults.legality-5}

A conversion to a type that requires `CallDefaults<Slots>` needs evidence for it, provided by a declaration with the
corresponding defaults and retained with the erased value. Widening to a type without the aspect drops it and leaves
an ordinary `Callable`. A conversion from `CallDefaults<S>` to `CallDefaults<S'>` is allowed when `S'` is a trailing
suffix whose labels are all in `S`; a forgotten slot becomes a required argument of its own type, and the conversion
wraps it in `Some`. An erased callable that retains the aspect may dispatch to a different provider on each call.

> **Planned for v0.17.0 (RFC-0265).** Conversions between callable types with defaults.

##### Dynamic Semantics {#spec.functions.callable-defaults.dynamics-1}

A call evaluates the callee once, then the explicit arguments in written order. The completion entry evaluates the
selected defaults in declaration order and enters the body once with the completed arguments. A default can use the
callable's captured state and the earlier argument slots. Converting a callable evaluates no defaults. A temporary
loan into an earlier by-value argument ends before the body is entered.

> **Planned for v0.17.0 (RFC-0265).** Evaluation order of the completion entry.

##### Legality Rule {#spec.functions.callable-defaults.legality-6}

The full call and the completion call each have a receiver-use contract, and a completion call checks the selected
contract for the whole operation, including the body. Both entries share one environment and one call budget, and a
`once` callable is consumed by either. Erasure preserves the ownership obligations of the hidden value. The completion
entry advertises one conservative effect bound for the body and all possible defaults, so a call that omits only an
effect-free slot may receive a wider static bound through the erased type; a fully supplied call has the effect bound
of the full entry.

> **Planned for v0.17.0 (RFC-0265).** One conservative contract for completion.

</details>
