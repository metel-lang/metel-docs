---
id: rfc-0265
title: "First-Class Callable Defaults"
date: '2026-12-02'
status: draft
updated: '2026-12-04'
tracking: 'https://github.com/metel-lang/metel-core/issues/2274'
bucket: undecided
---

> **Status — under review (2026-12-03).** Review the `CallDefaults` aspect, the completion row and the conversion rules.
>
> **Not scheduled (2026-12-03).** Moved out of v0.17.0 by the language owner; metel-core#2274 and #2277 are in the
> backlog. In v0.17.0 a function value with its defaults applied is a closure, `|host| connect(host, ..)` (RFC-0248
> section 4). What remains here is one value that can be called both with and without its defaults.

> **Status — accepted (2026-12-03).** Accepted by the language owner (2026-12-03)

> **Status — integrated (2026-12-03).** Integrated into reference/spec/functions/callable-types.md; every rule carries a Planned marker until CallDefaults lands

> **Status — under review (2026-12-03).** Amendment of RFC-0232 replaced the single Callable aspect this design refines; reopened to reconcile with CallOnce, CallMut and Call

> **To reconcile.** The text below refines a single `Callable` aspect with markers. RFC-0232 now has `CallOnce`,
> `CallMut` and `Call`. Its `complete` entry also needs a by-value receiver and the aspect's own associated type, which
> object safety does not allow. Until this is redesigned, a callable value promises no omitted arguments
> (GAP-FUNCTIONS-011).

> **Status — draft (2026-12-04).** It waits. An RFC is under review only while it is being settled (PROCESS.md). metel-core#2277 is its implementation issue.

## Summary

A callable can guarantee that some of its argument slots support omission. The guarantee is an
aspect, `CallDefaults<Slots>`, that sits beside `Callable<Args, Ret>` (RFC-0232) on the same value
or the same erased type. `Slots` is a row: it names the defaultable slots and their types, and
nothing else. The callable value supplies the computations that fill those slots.

```metel
dyn Callable<.{ .0: String, .1: i64, .2: boolean }, Conn>
  + CallDefaults<.{ .1: i64, .2: boolean }>
```

A final bare `..` in a call requests the defaults, using the binding and evaluation rules of
RFC-0248. Two callable values of one type may compute different defaults.

`CallDefaults` adds a second entry point, the completion entry, whose input row is fixed by
`Args` and `Slots`: each slot is wrapped in `Option`, and an omission is `Option::None`. The full
`Callable` entry point is unchanged.

## Motivation

RFC-0248 ties defaults to declarations. A caller can use `connect("db", ..)` when it resolves
`connect` directly. A function value can be stored, passed to generic code, or selected at
runtime. In those cases `Callable` evidence establishes the full signature, and the checker needs
further evidence before it accepts an omitted argument: proof that the callable can supply it.
Today there is no place to state that proof.

An adapter with a smaller signature works when an API always wants the same omissions. For
example, `fun dial_db(host: String) -> Conn { connect(host, ..) }` can be stored as
`fun(String): Conn`. A callable with first-class defaults lets one value serve callers that
supply different subsets of the arguments.

## 1. The `CallDefaults` aspect

```metel
aspect CallDefaults<..Args, Ret, ..Slots>: Callable<Args, Ret> {
    type Completion;                                    // synthesized, see section 3
    fun call_completing(self, input: Self::Completion) -> Ret;
}
```

Written on an erased callable, the first two arguments come from the `Callable` bound it refines,
so `dyn Callable<Args, Ret> + CallDefaults<Slots>` names the aspect in full. A bound reads the same
way: `F: Callable<Args, Ret> + CallDefaults<Slots>`.

**Rule 1 (the slots).** `Slots` is a row whose labels are labels of `Args`, each at the same type
it has in `Args`. This is the row-subset bound `Args: .{ Slots, .. }`, checked at every point that
names or implements the aspect. `Slots` states nothing about the default values or how they are
computed.

**Rule 2 (what an impl promises).** `CallDefaults<Slots>` says that for every legal call that omits
only slots of `Slots`, the callable can compute a value for each omitted slot and then run its
body. A type with no `CallDefaults` bound promises nothing about omission, so the ordinary written
type `fun(P…): R` has no defaults and means what RFC-0232 says.

**Rule 3 (the receiver and the markers).** `call_completing` follows the receiver and marker rules
of `Callable::call` for the same value. A value that is `CallMany` for `call` is `CallMany` for
`call_completing`. The two entries share one environment and one call budget (section 5).

**Rule 4 (who implements it).**

- A named function, method or associated function with RFC-0248 defaults implements
  `CallDefaults<Slots>` for every `Slots` that is a legal selection from its defaulted
  parameters (Rule 5). The compiler writes the impl, and the completion entry evaluates the
  declaration's default expressions.
- A closure literal gets no impl in this RFC. RFC-0248 gives a closure parameter no defaults, and
  the spelling for them belongs to a later design (section 8).
- A user-written impl for a user type is not part of the first version (resolution 2). A user
  type that implements `Callable` gets no `CallDefaults` impl until a later design gives
  the per-slot default computations a spelling.

**Rule 5 (a legal slot selection).** The first version advertises a trailing suffix of the
positional labels: omission is positional, so omitting slot `.1` while supplying `.2` has no
meaning without keyword names (section 2). `Slots` must therefore be a trailing suffix of `Args`'s
positional labels. A declaration whose defaulted parameters are not a suffix implements the aspect
only for the longest defaulted suffix.

## 2. Binding a call

The full argument row determines the parameter types and positions. `Slots` identifies which of them
can be omitted.

The first version uses positional function-value calls. Bind supplied positionals in order. A call
without `..` uses ordinary full-arity binding and the full `Callable` entry. A call with a final `..`
needs `CallDefaults<Slots>` evidence for the callee, and every unbound slot must be in `Slots`. A
missing required argument is diagnosed at the call site. This permits omitting a trailing suffix of
the positional arguments.

A caller that wants to omit a middle argument and supply a later one needs a callable contract
that exposes keyword names. That requires separate binding rules and is out of scope (resolution 4).

A generic caller must require `CallDefaults<Slots>` in its bound before it omits an argument. A
`Callable` bound alone gives no evidence for the missing slots, and `f(x, ..)` through it is an
error that names the bound to add.

## 3. The completion row

For a particular `Args` and `Slots`, `CallDefaults` has one completion input row, written
`Completion<Args, Slots>`. Keep each slot that is not in `Slots` at its ordinary type `T`. Wrap each
slot in `Slots` in `Option<T>`. Supply `Some(value)` for an explicit argument and `None` for an
omitted one.

`Completion<Args, Slots>` is compiler-known. A row-level "wrap these labels in `Option`" has no
ordinary spelling, so the associated type is synthesized for each impl rather than written by the
implementer.

| Contract | Input row |
|---|---|
| Full call | `.{ .0: String, .1: i64, .2: boolean }` |
| Completion, `Slots = .{ .1: i64, .2: boolean }` | `.{ .0: String, .1: Option<i64>, .2: Option<boolean> }` |

When every argument is supplied, use the full entry. When a legal call omits an argument, use
completion. Each erased type retains one completion signature for the whole contract, so the call
site needs neither a `CallDefaults` impl per arity nor a method specialized to the omitted slots.
`Option` describes the semantics of the input representation. Lowering may use equivalent presence
bits and values, or remove the distinction where the callee is known.

An ordinary parameter of type `Option<T>` follows the same rule. In a slot of that type the
completion input is `Option<Option<T>>`. An explicit `Option::None` is wrapped in `Some`, so it is
passed through as data. An outer `None` requests the declaration's default.

## 4. Conversions and bounds

**Rule 6 (providing evidence).** A conversion to a type that requires `CallDefaults<Slots>` must
have evidence for it. A named declaration with the corresponding defaults provides it at the
conversion, as in section 7.1. The evidence travels with the erased value the way `Copy`
evidence does (RFC-0232 resolution 1).

**Rule 7 (dropping the aspect).** Widening to a type without the aspect drops it. The result is an
ordinary `Callable` with the full signature, and its `call` entry is the one the original value
already had.

**Rule 8 (forgetting some slots).** A conversion from `CallDefaults<S>` to `CallDefaults<S'>` is
allowed when `S'` is a legal selection (Rule 5) and its labels all appear in `S`. The destination's
completion row differs from the source's: a forgotten slot is now a required argument of type `T`
rather than `Option<T>`. The conversion provides an adapter that wraps each forgotten slot in `Some`.
The conversion is defined by this adapter. Its cost is a lowering concern, and an implementation may
avoid it, for example by dispatching on presence bits.

**Rule 9 (erased dispatch).** An erased callable that retains `CallDefaults<Slots>` may dispatch
to a different provider on each call. The call site depends only on `Args`, `Slots` and `Ret`.

## 5. Evaluation, lifetimes and receiver use

Evaluate the callee once and evaluate the explicit arguments in written order. The completion entry
evaluates the selected defaults in declaration order and enters the body once with the completed
arguments. A default can use the callable's captured state and the earlier argument slots.
Instantiating or converting a callable evaluates no defaults. Ordinary call inference establishes
generic arguments independently of default expressions.

A generated completion implementation uses the declaration's lexical scope and checks the default
expressions under its bounds. Apply RFC-0248's loan rule to prepared arguments. A temporary loan
into an earlier by-value argument ends before body entry. Reborrowing the caller's referent follows
the ordinary lifetime and aliasing rules. A callable's captured loans remain subject to the
environment's ordinary ownership rules.

The full call and completion each have a receiver-use contract. A full call can require only shared
access even when completing omitted arguments needs exclusive access. A completion call checks the
selected contract for the whole operation, including the body. Both entries share the same
environment and call budget. For a `once` callable, using either entry consumes the one permitted
call. Erasure preserves the ownership obligations of the hidden value, including any linear
obligations.

## 6. Effects

A fully supplied call has the effect bound of the full entry. Reading a config file to supply an
omitted port affects only calls that evaluate that default. The initial `CallDefaults` contract
advertises a single conservative bound for the body and all possible defaults. A call that omits
only an effect-free slot may therefore receive a wider static bound through that erased interface.
Per-slot effect evidence is a design choice for RFC-0245 interoperability and is out of scope for
the first version (resolution 3). Runtime evaluation always runs only the selected defaults.

## 7. Worked examples

These examples use declaration defaults from RFC-0248. `Dial` is an alias for the contract in
section 1. The first version names the aspect explicitly, as below; a shorter written
function-type spelling is deferred (resolution 1).

```metel
type Dial = dyn Callable<.{ .0: String, .1: i64, .2: boolean }, Conn>
          + CallDefaults<.{ .1: i64, .2: boolean }>
          + CallMany + CallShared;
```

### 7.1 A callable selected at runtime

```metel
fun local(host: String, port: i64 := 15432, tls: boolean := false) -> Conn {
    connect(host, port, tls)
}

fun prod(host: String, port: i64 := 5432, tls: boolean := true) -> Conn {
    connect(host, port, tls)
}

let local_dial: Dial := local;
let prod_dial: Dial := prod;
let dial := if (dev) { local_dial } else { prod_dial };

dial("db", ..);             // local gets (15432, false), prod gets (5432, true)
dial("db", 6100, ..);       // 6100 plus the selected TLS default
dial("db", 6100, false);    // full entry point
```

A generic caller can make the first call when its bound requires the same aspect:

```metel
fun open<F: Callable<.{ .0: String, .1: i64, .2: boolean }, Conn>
          + CallDefaults<.{ .1: i64, .2: boolean }>>(dial: F) -> Conn {
    dial("db", ..)
}
```

With the `Callable` bound alone, `dial("db", ..)` is an error: the bound supplies no evidence for
the missing port and TLS flag. A projection to `fun(String, i64, boolean): Conn` drops the aspect
(Rule 7) and exposes only the full entry point.

### 7.2 Defaults can use earlier arguments

```metel
fun routed(host: String, port: i64 := read_config_port(&host),
           tls: boolean := port == 443) -> Conn {
    connect(host, port, tls)
}

let dial: RoutedDial := routed;
dial("db", ..);            // read the config, then compute TLS from that port
dial("db", 443, ..);       // compute TLS from 443, skip the config read
dial("db", 443, true);     // evaluate neither default
```

`RoutedDial` uses the same rows as `Dial` and advertises a completion effect bound that permits
`read_config_port`. The port default may inspect `host` temporarily, and the body still receives
`host` by value. If only the full entry is called, the config lookup is outside its effect bound.

### 7.3 Forgetting a slot

```metel
let strict: dyn Callable<.{ .0: String, .1: i64, .2: boolean }, Conn>
          + CallDefaults<.{ .2: boolean }> := dial_value;

strict("db", 6100, ..);    // TLS default still available
strict("db", ..);          // error: `port` is not defaultable in this type
```

The conversion from `CallDefaults<.{ .1: i64, .2: boolean }>` forgets slot `.1` (Rule 8). Its
completion row becomes `.{ .0: String, .1: i64, .2: Option<boolean> }`, and the conversion wraps
the port in `Some`.

### 7.4 Row expansion supplies arguments before completion

Under the general contextual call assembly proposed with RFC-0255 and RFC-0256, take `args` to be
`("db", 6100)`. `dial(..args, ..)` binds those values to the host and port slots, then asks the
callable to supply TLS. If the expanded row supplies more positionals than the signature accepts,
ordinary arity checking rejects the call before completion. An empty section supplies zero
arguments and the trailing bare marker requests defaults. For `Dial`, a call with an empty section
still lacks the required `host`.

## 8. Interactions and scope

- **RFC-0275, RFC-0095** (2026-12-16). A call through a value of a function's own type is a direct call of its
  declaration, so `..` and keyword arguments work there statically. That is the static case of this RFC; `CallDefaults`
  carries defaults through erased values, where the declaration is not known. A function's own type would satisfy
  `CallDefaults` for its declared defaults only where it implements the run-time `Call` that `CallDefaults` refines:
  an ordinary function without static parameters. A comptime function, or one with written static parameters, gets
  neither (RFC-0293 section 8), so no bound calls it at run time without `@` (adversarial review, 2026-12-17).
- **RFC-0248** owns declaration defaults, the final bare marker and the rules for evaluation,
  inference and loans. This RFC preserves its rules for ordinary declarations. The treatment of a
  redundant `..` on a plain function-value call belongs to RFC-0248.
- **RFC-0161 and RFC-0232** own full `Callable` evidence, receiver dispatch, markers and erased
  function types. `CallDefaults` is an aspect in that scheme: it refines `Callable`, erases as an
  extra bound on the `dyn`, and widens by being dropped. RFC-0232's `Callable` keeps two type
  arguments.
- **RFC-0208** supplies argument-row machinery, and the row-subset bound in Rule 1 uses the row
  bounds of RFC-0243. RFC-0255 and RFC-0256 own contextual extraction and general argument
  expansion.
- **RFC-0245** owns effect bounds, including the bounds carried by erased callable operations.
- **RFC-0252 and RFC-0275** can expose the aspect on a named opaque closure while hiding its
  captures. The spelling of defaults on closure call parameters belongs to a later design. Named
  declarations provide the first impls.
- Constructors use the binding interface owned by RFC-0100 and RFC-0114. The initial proposal deals
  with fixed call signatures, with variadic callable conversion and whole-rest defaults to be
  reviewed separately.

## Alternatives

- **Store defaults in values with only a full signature.** A call that omits an argument would need
  runtime checking or additional evidence to guarantee that the value can fill the gap.
- **A third argument on `Callable`, `Callable<Args, Ret, Slots>`.** The defaults would live in the
  central type. Every existing `Callable` bound would change, a default-free callable would write
  `Slots = .{}` everywhere, and RFC-0232 chose two arguments deliberately.
- **A marker with no row, such as `CallDefaultable`.** The slot set would be implied by the
  declaration. A generic caller could not be checked against its bound, which is the reason for the
  RFC.
- **Put exact default values in the type.** Constants can be represented this way. Computations that
  read earlier arguments or capture runtime state need another mechanism, and values with different
  defaults need a common type for runtime selection.
- **Give each permitted argument shape a callable entry.** This makes each shape explicit, with a
  potential multiplication of erased entries when arbitrary subsets are permitted. A fixed
  completion row gives all omission patterns a single input shape.

## Design resolutions

1. **Written form of a type that carries `CallDefaults`.** The first version names the aspect
   explicitly: `dyn Callable<Args, Ret> + CallDefaults<Slots>`, as in section 7. The conversion
   from a declaration is the implicit coercion of Rule 6. RFC-0240 is implemented and says
   nothing about defaults, so a shorter spelling inside the `fun(...)` form needs a separate
   follow-up RFC that amends RFC-0240's grammar and fixtures, and must be checked against
   RFC-0248's default syntax in parameter position. It would add sugar for this type and
   would not alter it.
2. **User-written impls.** Deferred. The first version gives `CallDefaults` impls to named
   declarations only (Rule 4). A user-written impl needs a spelling for the per-slot default
   computations and for how they name earlier arguments and captured state. That is a separate
   design and changes no rule here.
3. **Effect and receiver contract of completion.** One conservative contract for the whole
   completion entry in the first version (section 6). Per-slot precision through erasure,
   especially a pure default paired with an effectful or consuming one, waits for RFC-0245's
   erased effect bounds.
4. **Keyword-capable callables, variadic values and whole-rest defaults.** Out of scope for the
   first version. Rule 5's suffix restriction is the part to lift first, once a callable contract
   exposes keyword names.

## Validation and integration

Check runtime selection across two providers, a generic caller with and without the `CallDefaults`
bound, and erasure to the full signature. Check that completion fills only omitted slots, runs them
in declaration order, and passes an explicit `Option::None` through as data. Check the row-subset
rule for `Slots`, the suffix restriction, and forgetting a slot (Rule 8). Exercise a default that
borrows an earlier argument, a mutating completion, and one shared call budget across full and
completion entries. Check the effect bounds for both paths. Add spec-anchored fixtures when the
design is integrated.

## Preferred direction (2026-12-03)

Not accepted and not reviewed. The language owner asked for this to be recorded as the preferred way to reconcile this
RFC with the callable aspects. It waits on joined disjoint rows (RFC-0270) and existential types (RFC-0274).

```metel
aspect CallDefaults<..Required, ..Slots, Ret> {
    fun call_completing<..Given, ..Omitted>(&self, required: .{ Required }, given: .{ Given }) -> Ret
        where Slots = ..{ Given, Omitted };
}
// bounds held by one package: Call<.{ Required, Slots }, Ret> and CallDefaults<Required, Slots, Ret>
```

| Part of the design | How it is expressed |
|---|---|
| The completion row, its `Option` wrapping and associated type | gone: supplied slots keep their plain types |
| The link between the full signature and the defaults | the join of `Required` and `Slots` |
| Defaults beside the full call on one value | a package holding both bounds |
| `var` and `once` callables | opening the package, with a variant of the method for each receiver |
| Dropping the defaults | repacking with fewer bounds |
| Forgetting some slots | an adapter that moves them into `Required` and passes them on as supplied |
| Omitting a slot that is not trailing, by name | the same method |

It needs:

- joined disjoint rows, their equations and a way to split a record along them (RFC-0270);
- existential packages that keep a method generic only over rows, which today's objects leave out of their interface
  (RFC-0252);
- run-time knowledge of which slots were supplied. It is what `Option` carried, moved out of the types;
- compiler-written implementations. A hand-written one would have to ask whether a slot was supplied, which no
  construct allows. The first version gives implementations to named declarations only.

---

## Review notes (2026-12-03)

Not accepted and not reviewed. A possible way to reconcile this RFC with the three callable aspects, kept for the next
review. The language owner chose earlier the same day that `CallDefaults` requires `Call`.

```metel
aspect CallDefaults<..Args, Ret, ..Slots> requires Call<Args, Ret> {
    fun call_completing(&self, input: Completion<Args, Slots>) -> Ret;
}
```

- **Only `Call` has defaults.** The only providers in the first version are named declarations, which are `Call`. The
  receiver is `&self`, so the consuming and exclusive forms of section 5 are not needed.
- **One object, not an added bound.** `dyn CallDefaults<..>` has one principal aspect and upcasts to `dyn Call<..>`,
  which replaces Rules 6 and 7. The object rules of RFC-0232 section 4, upcasting and `+ Copy`, would have to cover it.
- **No associated type.** `Completion<Args, Slots>` is a compiler-known type that wraps each slot of `Slots` in
  `Option`. It depends only on the aspect's arguments, so a method that names it can be dispatched through an object.
- **Forgetting some slots** (Rule 8) converts one object to another without being an upcast. It would be left as a gap.

The cost is that `Completion` is a compiler special case. The alternative is to leave this RFC under review until
compile-time evaluation can express that type.

---

## Decision

**Outcome:** Accepted (language owner, 2026-12-03). Callable defaults are the aspect
`CallDefaults<Slots>`, refining `Callable<Args, Ret>` and erasing as an extra bound on the same
`dyn`. `Slots` is a row of the defaultable labels and types, a trailing suffix of the positional
labels. The completion entry takes the full argument row with each slot wrapped in `Option`.
Conversions provide evidence, drop the aspect, or forget slots by an adapter. The first version
gives impls to named declarations only and uses one conservative effect and receiver contract.
