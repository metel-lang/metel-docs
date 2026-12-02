---
id: rfc-0265
title: "First-Class Callable Defaults"
date: '2026-12-02'
status: under-review
updated: '2026-12-02'
tracking: 'https://github.com/metel-lang/metel-core/issues/2274'
---

> **Status — under review (2026-12-02).** Scheduled for design review in the v0.17.0 Function types stage. Review the omission guarantee, erased completion entry and callable contracts.

## Summary

Let a callable type explicitly guarantee that some argument slots support
omission. The callable value supplies the computations that fill those slots.
A final bare `..` requests those defaults, using the binding and evaluation
rules of RFC-0248. Two callable values of the same type may compute different
defaults.

Keep the full `Callable` entry point from RFC-0232. A value that exposes
first-class defaults also exposes a completion entry point with a fixed
argument row. The row represents an omission with `Option::None`.

## Motivation

RFC-0248 ties defaults to declarations. A caller can use `connect("db", ..)`
when it resolves `connect` directly. A function value can be stored, passed to
generic code, or selected at runtime. In those cases ordinary `Callable`
evidence establishes the full signature. To accept an omitted argument safely,
the checker also needs evidence that the callable can supply it.

An adapter with a smaller signature works when an API always wants the same
omissions. For example, `fun dial_db(host: String) -> Conn { connect(host, ..) }`
can be stored as `fun(String): Conn`. A callable with first-class defaults lets
the same value serve callers that supply different subsets of the arguments.

## 1. Callable contract

The full argument row determines the parameter types and positions. The
additional contract identifies the defaultable slots in that row. Each slot
in the contract must exist in the full row and retain its declared type.
Every callable satisfying that contract must be able to supply a value when
one of those slots is omitted at a legal call site. The contract does not
publish the actual default values or their computations.

A conversion to a type that requires first-class defaults must provide evidence
for that contract. A named declaration with the corresponding defaults can
provide the evidence at conversion. A generic caller must require the omission
guarantee in its bound before omitting an argument. An erased callable type
that retains the guarantee may dispatch to different providers at runtime.
The ordinary written type `fun(P…): R` exposes the full signature alone.

The initial proposal uses positional function-value calls. Bind supplied
positionals in order. A call without `..` uses ordinary full-arity binding.
With a final `..`, every unbound slot must be in the advertised defaultable
set. Diagnose a missing required argument at the call site. This permits omitting a trailing suffix of the
positional arguments. A caller that wants to omit a middle argument while
supplying a later one would need a callable contract that exposes keyword
names, which requires separate binding rules.

## 2. Completion uses a fixed argument row

For a particular callable contract, give the completion entry point one
fixed input row. Keep each required slot at its ordinary type `T`. Wrap
each advertised defaultable slot in `Option<T>`. Supply `Some(value)` for
an explicit argument and `None` for an omitted one.

For example, the following callable has two defaultable slots.

| Contract | Input row |
|---|---|
| Full call | `.{ .0: String, .1: i64, .2: boolean }` |
| Completion | `.{ .0: String, .1: Option<i64>, .2: Option<boolean> }` |

When every argument is supplied, use the existing full call. When a legal
call omits an argument, use completion. Each conversion to an erased type
retains one completion signature for the whole contract. The call site
needs neither a separate `Callable` implementation per arity nor a generic
method specialized to the omitted slots. `Option` describes the semantics
of the input representation. The implementation may lower it to equivalent
presence bits and values or optimize the distinction away.

An ordinary parameter of type `Option<T>` follows the same rule. In a
defaultable slot of that type, the completion input is `Option<Option<T>>`.
An explicit `Option::None` is wrapped in `Some`, so it is passed through as
data. An outer `None` requests the declaration's default.

## 3. Evaluation, lifetimes and receiver use

Evaluate the callee once and evaluate the explicit arguments in written
order. The completion entry evaluates selected defaults in declaration order
and enters the body once with the completed arguments. A default can use the
callable's captured state and the earlier argument slots. Instantiating or
converting a callable evaluates no defaults. Ordinary call inference
establishes generic arguments independently of default expressions.

A generated completion implementation uses the declaration's lexical scope
and checks the default expressions under its bounds. Apply RFC-0248's loan
rule to prepared arguments. A temporary loan into an earlier by-value
argument ends before body entry. Reborrowing the caller's referent follows
the ordinary lifetime and aliasing rules. A callable's captured loans remain
subject to the environment's ordinary ownership rules.

The full call and completion each have a receiver-use contract. A full call
can require only shared access even when completing omitted arguments needs
exclusive access. A completion call checks the selected contract for the
whole operation, including the body. Both entries share the same environment
and call budget. For a `once` callable, using either entry consumes the one
permitted call. Erasure preserves the ownership obligations of the hidden
value, including any linear obligations.

## 4. Effects

A fully supplied call has the effect bound of the full entry. Reading a
config file to supply an omitted port affects only calls that evaluate that
default. The initial erased completion contract may advertise a single
conservative bound for the body and all possible defaults. A call that omits
only an effect-free slot may therefore receive a wider static bound through
that erased interface. This makes precise per-slot effect evidence a design
choice for RFC-0245 interoperability. Runtime evaluation always runs only the
selected defaults.

## 5. Worked examples

These examples use declaration defaults from RFC-0248 with the `:=` separator
specified by RFC-0136. `Dial` stands for the contract in section 2. The spelling
of that type and of the conversions that expose its completion capability
remains open.

### 5.1 A callable selected at runtime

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

A generic caller can make the first call when its bound requires the same
omission guarantee. By itself, a full-signature `Callable` bound supplies
no evidence for the missing port and TLS flag. A projection to
`fun(String, i64, boolean): Conn` exposes only the full entry point.

### 5.2 Defaults can use earlier arguments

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

`RoutedDial` uses the same argument rows as `Dial` and advertises a
completion effect bound that permits `read_config_port`. The port default
may inspect `host` temporarily, and the body still receives `host` by value. If only the full entry is called, the config lookup is
outside its effect bound.

### 5.3 Row expansion supplies arguments before completion

Under the general contextual call assembly proposed with RFC-0255 and
RFC-0256, take `args` to be `("db", 6100)`. `dial(..args, ..)` binds those
values to the host and port slots, then asks the callable to supply TLS.
If the expanded row supplies more positionals than the signature accepts,
ordinary arity checking rejects the call before completion. An empty section
supplies zero arguments and the trailing bare marker requests defaults.
For `Dial`, a call with an empty section still lacks the required `host`.

## 6. Interactions and scope

- **RFC-0248** owns declaration defaults, the final bare marker and the
  rules for evaluation, inference and loans. This RFC preserves its rules
  for ordinary declarations. The treatment of a redundant `..` on a plain
  function-value call belongs to RFC-0248.
- **RFC-0161 and RFC-0232** own full `Callable` evidence, receiver dispatch
  and erased function types. This RFC needs evidence for the companion
  completion contract. The fixed input shape is chosen for erased dispatch.
- **RFC-0208** supplies argument-row machinery. RFC-0255 and RFC-0256 own
  contextual extraction and general argument expansion.
- **RFC-0245** owns effect bounds, including the bounds carried by erased
  callable operations.
- **RFC-0252 and RFC-0264** can expose the omission guarantee on a named
  opaque closure while hiding its captures. The spelling of defaults on
  closure call parameters belongs to a later design. Named declaration
  adapters provide a starting point for the completion contract.
- Constructors use the binding interface owned by RFC-0100 and RFC-0114.
  The initial proposal deals with fixed call signatures, with variadic
  callable conversion and whole-rest defaults to be reviewed separately.

## Alternatives

- **Store defaults in values with only a full signature.** A call that
  omits an argument would need runtime checking or additional evidence to
  guarantee that the value can fill the gap.
- **Put exact default values in the type.** Constants can be represented
  this way. Computations that read earlier arguments or capture runtime
  state need another mechanism, and values with different defaults need a
  common type for runtime selection.
- **Give each permitted argument shape a callable entry.** This makes each
  shape explicit, with a potential multiplication of erased entries when
  arbitrary subsets are permitted. A fixed completion row gives all
  omission patterns a single input shape.

## Open questions

1. How do public types and generic bounds name the defaultable slots and
   their completion operation? What explicit conversion should expose
   defaults from a declaration or from a custom callable value?
2. Should an erased conversion be able to forget some defaultable slots
   while retaining the rest? Forgetting a subset changes the fixed input
   row and may require an adapter. Projection to the full signature can
   use the existing full entry point.
3. Is a single conservative effect and receiver contract for completion
   sufficient for the first implementation? Identify cases that need
   per-slot precision through erasure, especially a pure default paired
   with an effectful or consuming one.
4. How should the contract compose with keyword-capable callable types,
   variadic values and whole-rest defaults?

## Validation and integration

Check runtime selection across two providers, a generic caller with and
without the omission guarantee, and erasure to the full signature. Check
that completion fills only omitted slots, runs them in declaration order,
and passes an explicit `Option::None` through as data. Exercise a default
that borrows an earlier argument, a mutating completion, and one shared call
budget across full and completion entries. Check the effect bounds for
both paths. Add spec-anchored fixtures when the design is integrated.

## Decision

**Outcome:** Pending review.
