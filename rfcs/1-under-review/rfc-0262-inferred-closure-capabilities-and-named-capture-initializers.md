---
id: rfc-0262
title: "Inferred Closure Capabilities"
date: '2026-12-01'
status: under-review
updated: '2026-12-06'
tracking: 'https://github.com/metel-lang/metel-core/issues/2259'
bucket: addition
---

> **Status — under review (2026-12-01).** Scheduled for design review in the Function types stage

> **Design complete (2026-12-06).** Two questions are settled: a written qualifier states a floor (in "Explicit
> qualifiers"), and `var` is inferred from `[&var x]` captures and from calls of captured `var` callables, not from a
> write to a by-value capture. The gaps found against the checker are closed: calls of captured callables and literals
> in higher-order positions (section 1), diagnostics (section 2), rollout (section 3). What remains is the review's
> decision.

> **Scope (2026-12-04).** Named capture initializers, formerly section 2, moved to
> [RFC-0273](../0-draft/rfc-0273-named-capture-initializers.md). Only the inference is planned for the Function types
> stage. The question about overloaded contexts is gone, because overloading of free functions is removed
> (metel-core#2112).

## Summary

Infer a closure literal's call multiplicity and mutation from its captures and body.
At a typed boundary, check the literal's inferred capabilities against the written callable
contract. Keep public callable types explicit. A reusable, read-only callable continues to
use the bare function-type spelling.

## Motivation

A closure literal without an expected type defaults to *many* and *reading*.
The checker already determines whether the closure moves a non-`Copy` capture out or
requires exclusive access to a capture. Today it can make that determination and still
reject a literal for omitting `once` or `var`. A fixed expected type can currently supply
those qualifiers, so moving a literal into a local binding can change whether it needs
them written. The body provides the same ownership evidence in either position.

## 1. Infer the capabilities of a literal

After resolving the types, captures and operations of a literal, classify the two axes
independently.

| Evidence in the closure | Inferred capability |
|---|---|
| A call can consume a non-`Copy` capture under the existing ownership rules | `once` |
| The body calls a captured callable whose type is `once` | `once` |
| The captures and body permit repeated calls | *many* |
| The literal captures a binding as `[&var x]`, whatever the body does through it | `var` |
| The body calls a captured callable whose type is `var` | `var` |
| The capture mutation rules permit shared calls | *reading* |

A call of a captured callable held by value takes that callable's own capabilities: a closure that calls a captured
`once` function is `once`, because the call consumes the capture, and one that calls a captured `var` function is
`var`. A callable held only by reference does not give the literal a capability: calling a `once` one through a
reference is an error today (`T0019`) and stays one, since a reference never grants the consumption. This is how a
literal that only composes other callables, as the lowering of `>->` does (RFC-0258), gets its capabilities. A captured
callable's type is already known when the literal is classified, so classification needs no fixed point.

A body that consumes one capture and calls a captured `var` callable can infer `once var`.

**A write to a by-value capture is not evidence.** A literal that assigns to a capture taken by value, takes `&var` of
it, or calls a `&var self` method on it still needs `var` written, as today (`T0028`). The closure then mutates its own
copy and the original binding is unchanged, which is a choice about how the value is captured; the author usually
means `[&var x]`, and the error asks which. This RFC infers capabilities after the capture mode is chosen and does not
choose the mode, so it leaves that error where it is. A `[&var x]` capture states the choice, and a call of a captured
`var` callable the author already holds by value, so those two are inferred. A capture written `[&var x]` forces `var`
even if the body only reads `x`, as today.
The classification is the one the type checker already runs on the literal's body
(`closure_uses.rs`), because the type has to be known while types are inferred, before the move checker runs. It sees a
capture, or a field of it, taken by value in a position that takes ownership, on any path: a call that can consume
counts, and a consume followed by writing the capture back does not count as a restore (`s = …` after `take(s)` still
makes the literal `once`). The move checker's own check of a consumed capture stays as a backstop and cannot
disagree about a literal this classification calls many. Moving a branch-local value has no effect on a closure's call
multiplicity. A more precise classification, one that sees a restoration, may come later; it would only turn some
`once` literals into *many*, and widening already lets those fill a `once` slot. For a generic capture,
classify using the bounds in force at the definition. A type parameter with a `Copy` bound
allows copying its captured value. A later instantiation does not upgrade the published
capability of the generic definition.

`copy` and linear obligations continue to follow their own rules. A literal can be
`many` and move-only. For example, a closure that owns a `String` and only reads it can
be called repeatedly, even though its environment cannot be copied.

### Expected types and written contracts

Parameter and result types can still come from the expected callable type. Once those types
and body operations are resolved, classify the literal and then compare its inferred
capabilities with the expected ones, per axis:

- **The expected type fixes the qualifiers** (a written callable type at a `let` ascription, a parameter, a field, a
  return, a typed block tail). The literal is created at the expected capabilities when its inferred ones fit them: a
  `many` literal fills a `once` slot and a reading literal fills a `var` slot. A consuming literal cannot fill a `many`
  slot, even if the receiving function happens to call it only once. This is the rule of
  [first-order widening](../4-implemented/rfc-0152-function-type-multiplicity-widening.md), applied when the literal is
  created, so it also holds where an existing value would not widen: `|| { 1 }` fills `Option<once fun(): i64>`,
  as it does today.
- **The expected type does not fix the qualifiers** (no expected type, an unresolved inference variable, a bare generic
  parameter). The literal takes its inferred capabilities, and a later check of a bound sees those.

The capability of a binding or field with a written type remains the one that type exposes. A binding without a written
type has the literal's inferred capabilities, so `let take := [owned] || { owned };` is `once` and a second call is the
existing move error.

The count of calls observed elsewhere is not evidence that a
particular literal is safe to invoke repeatedly, and the number of times a function calls
a parameter does not determine the API contract it intends to promise.

Private definitions and local expressions can use ordinary type inference where it already
determines a type. An API must still state its public callable types under the existing
public signature rules. A written type states the capability it exposes, including when
the bare type spells *many* and *reading*. A local literal in the body of a public
function still infers its own capabilities. This RFC adds no `many` keyword.

### Explicit qualifiers on a literal

A `once` or `var` written on a literal states a floor. The literal's type has at least that capability on that axis,
and its inferred capability can only raise it. A qualifier the body does not need is allowed, and the literal has the
written type. A qualifier weaker than the body needs is not possible to write: the body decides, and a literal that
consumes a capture but is written without `once` is `once` where nothing expects otherwise, and an error where the
expected type is reusable. Everything after the literal is created is the type's: it widens by the rules above and
never narrows.

For an explicitly `once` literal whose body only reads, and an explicitly `var` literal whose body does not write:

| | Through its binding | In a `once` / `var` slot | In a reusable / reading slot |
|---|---|---|---|
| `[n] once \|\| { n }` (`n: i64`) | `once fun(): i64` | accepted | rejected: the literal is `once` |
| `[&var c] var \|\| { c }` | `var fun(): i64` | accepted | rejected: the literal is `var` |

Both rows are the checker's behavior today. A qualifier states how the literal may be used, as a written type does
(`let a: once fun(): i64 := …`), for example to keep a callback's contract narrow or to give the arms of a conditional
one type. `[&var x]` continues to force `var`.

### Worked examples

Examples use the current pipe spelling for callable types.

```metel
fun take_once(callback: once fun(): String) -> String {
    callback()
}

fun read_twice(callback: fun(): i64) -> i64 {
    callback() + callback()
}

fun main() {
    let owned := "hello".to_string();
    let take := [owned] || { owned };                 // once
    assert(take_once(take) == "hello");

    let text := "abc".to_string();
    let read := [&text] || { text.len() };            // many, reading
    assert(read_twice(read) == 6);

    var count := 0;
    let tick := [&var count] || { count += 1; count }; // many, var: `[&var count]` says so
    assert(tick() == 1);
    assert(tick() == 2);
}

pub fun compute(callback: once fun(): String) -> String {
    callback()
}
```

With a written reusable `fun(): String` contract, a callback that returns an
owned non-`Copy` capture is rejected. Adding `once` to that literal cannot make it fit.
If the API permits one call, its callable parameter should expose the `once` contract.

## 2. Diagnostics

A literal that does not fit its expected type is reported at the literal, naming the capture or operation that decides
the capability and the expected contract. For a consuming literal in a reusable slot: `closure consumes captured
`owned`, but the expected `fun(): String` can be called more than once; take `once fun(): String` or stop moving
`owned``. The error code is `T0027` for a consuming literal and `T0028` for a mutating one, as for the written-qualifier errors
today, and the advice to "write `once`" or "write `var`" goes where nothing expects the capability, since inference
supplies it.

A literal bound without a written type and used later at a typed position has no expected type where it is written, so
the mismatch appears at the use (`cannot unify once fun(): String with fun(): String` today). That is the common way
to meet the rule once the qualifier is no longer written, so the use-site error carries a note at the literal: the
capture or operation that made it `once` or `var`. Errors about the capture mode
stay as they are: a write through a `[&x]` capture still asks for `[&var x]`, and a write to a by-value capture still
asks for `var`, `[&var x]` or no write (`T0028`), because the capture list states how a value is captured and this RFC
does not infer it.

## 3. Compatibility and rollout

The change only accepts programs that were errors: a literal that consumes a capture, captures `[&var x]` or calls a
captured `var` callable, without a written qualifier and without an expected type that supplies one. No accepted program changes meaning, because an accepted
literal already had the capabilities its qualifiers wrote, and inference of an accepted literal gives the same ones
plus the written floor.

- **Spec.** Closures legality-8 becomes "the literal's call multiplicity follows its body", and legality-25 "the
  literal is `var` when it captures `[&var x]` or calls a captured `var` callable, and a write to a by-value capture
  still needs `var` written", with the expected-type check as the error; legality-18 covers the expected type that does not fix a qualifier;
  `call-multiplicity.md` no longer says the qualifier is "written when the body" needs it.
- **Fixtures.** The negative fixtures for an unqualified consuming literal, or one with `[&var x]`, with no expected
  type become positive. Those for a write to a by-value capture stay negative (`T0028`), and so do the ones with a
  reusable or reading expected type, with the new message.
- **Implementation.** The ownership analysis that today verifies the default reports the capability it found and the
  literal's type takes it. The checker needs no new analysis. `>->` (#2346) lowers to a literal and takes its
  `once` and `var` from the captured stages, as the table in section 1 gives.

## 4. Relationship to other RFCs

- [RFC-0050](../4-implemented/rfc-0050-closure-capture-lists.md) and
  [RFC-0157](../4-implemented/rfc-0157-copy-and-clone-model-re-analysis.md) supply explicit
  capture lists and capture ownership. A bare capture still copies a `Copy` value and moves other owned values.
- [RFC-0134](../4-implemented/rfc-0134-closure-call-capability.md) and
  [RFC-0153](../4-implemented/rfc-0153-closure-mutation-axis.md) supply the two call axes.
  This proposal changes when they must be written on literals. Existing
  [first-order widening](../4-implemented/rfc-0152-function-type-multiplicity-widening.md)
  still applies. RFC-0232 owns widening inside higher-order types.
- [RFC-0161](rfc-0161-callable-object-contract-dyn-callable.md) and
  [RFC-0232](rfc-0232-function-types-as-regular-types.md) own callable markers and
  representation. The same classification supplies the closure's `CallMany` and
  `CallShared` evidence if that representation lands. This RFC specifies source
  behavior and can use the current callable representation.
  [RFC-0240](rfc-0240-spelling-of-written-function-types.md) owns the spelling of written
  callable types. [RFC-0219](../4-implemented/rfc-0219-the-copy-function-type-qualifier.md)
  owns the `copy` qualifier.
- [RFC-0164](rfc-0164-mutating-closures-with-a-propagating-are-call-once.md) owns whether
  an escaping `?` in a `var` closure requires `once`. If adopted, that rule feeds the
  same inference.
- [RFC-0194](rfc-0194-linear-closures-and-captures.md) owns the obligation to call a
  linear closure. Inferring an affine `once` capability adds no
  exactly-once obligation. [RFC-0197](rfc-0197-generic-closures.md) owns generic closure
  literals, and this proposal adds no inferred let-polymorphism
  ([RFC-0196](../4-implemented/rfc-0196-remove-inferred-let-polymorphism.md)).
- [RFC-0258](rfc-0258-function-composition.md) lowers `>->` to a closure literal and takes its capabilities from
  this RFC, through the calls of captured callables in section 1.
- [RFC-0245](../0-draft/rfc-0245-effect-rows-and-marker-effects.md) owns effect tracking. Effects of the closure
  body belong to invocation.

## Alternatives

**Keep the current defaults and improve the fix-it.** This keeps capability spelling
visible on every untyped consuming or mutating literal at the cost of writing information
the compiler already has. It also keeps the difference between a local binding and a
typed position.

**A written qualifier as a contract over an independent intrinsic capability.** The literal would keep its inferred
capabilities as a second, separate fact, and a written `once` or `var` would only widen them. It needs two capability
sets on every closure type, and the only observable difference from a floor is a literal that is later used through the
intrinsic capability, which a written type cannot expose. The floor gives the same results through every binding and
slot and keeps one set. It is also how the qualifiers behave today.

**Infer the capture mode as well.** Choosing among move, borrow and clone can alter source
availability, borrow lifetimes or when code runs. The capture list continues to state those
choices explicitly. Capability inference follows after those choices.

## Open questions

None. The two that were open are settled: the meaning of an explicit qualifier on a literal, under "Explicit
qualifiers on a literal" (the alternative is weighed under Alternatives), and a write to a by-value capture, under
section 1 (the capture list, not the body, says how a value is captured).

## Decision

**Outcome:** Pending review. The design is complete: accept it to put the stage's implementation (inference, then
`>->`) in motion.
