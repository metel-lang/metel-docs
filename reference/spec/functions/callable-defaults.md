---
sidebar_position: 3.6
---

# Callable defaults

> **Planned for v0.17.0 (RFC-0265).** A callable can guarantee that trailing argument slots support omission. Today a default belongs only to a declaration called directly.

A callable type can guarantee that some of its argument slots support omission. The guarantee is the aspect
`CallDefaults<Slots>`, which refines `Callable<Args, Ret>` on the same value or the same erased type. `Slots` is a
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
