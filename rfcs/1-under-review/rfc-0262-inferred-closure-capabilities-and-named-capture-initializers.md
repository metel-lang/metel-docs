---
id: rfc-0262
title: "Inferred Closure Capabilities and Named Capture Initializers"
date: '2026-12-01'
status: under-review
updated: '2026-12-01'
tracking: 'https://github.com/metel-lang/metel-core/issues/2259'
---

> **Status — under review (2026-12-01).** Scheduled for design review in the Function types stage

## Summary

Infer a closure literal's call multiplicity and mutation from its captures and body.
At a typed boundary, check the literal's inferred capabilities against the written callable
contract. Keep public callable types explicit. A reusable, read-only callable continues to
use the bare function-type spelling.

Allow a capture to bind the result of an ordinary expression at creation time.
`[snapshot = source.clone()]` replaces the special `[source.clone()]` capture form.
The same syntax can capture a projection or a computed value.

## Motivation

A closure literal without an expected type defaults to *many* and *reading*.
The checker already determines whether the closure moves a non-`Copy` capture out or
requires exclusive access to a capture. Today it can make that determination and still
reject a literal for omitting `once` or `var`. A fixed expected type can currently supply
those qualifiers, so moving a literal into a local binding can change whether it needs
them written. The body provides the same ownership evidence in either position.

Capture lists make ownership choices visible. Their dedicated `[x.clone()]` form resembles
an expression, yet only that one call shape is legal. An initialized capture can use
ordinary expression typing and expose the name of the captured value to the reader.

## 1. Infer the capabilities of a literal

After resolving the types, captures and operations of a literal, classify the two axes
independently.

| Evidence in the closure | Inferred capability |
|---|---|
| A call can consume a non-`Copy` capture under the existing ownership rules | `once` |
| The captures and body permit repeated calls | *many* |
| A call needs exclusive access under the existing capture mutation rules | `var` |
| The capture mutation rules permit shared calls | *reading* |

A body that consumes one capture and mutates another can infer `once var`.
A capture written `[&var x]` continues to force `var` even if the body only reads `x`.
The analysis uses reachability and ownership of the captured places, including conditional
and partial moves and any restoration the existing ownership rules recognize. Moving a
branch-local value has no effect on a closure's call multiplicity. For a generic capture,
classify using the bounds in force at the definition. A type parameter with a `Copy` bound
allows copying its captured value. A later instantiation does not upgrade the published
capability of the generic definition.

`copy` and linear obligations continue to follow their own rules. A literal can be
`many` and move-only. For example, a closure that owns a `String` and only reads it can
be called repeatedly, even though its environment cannot be copied.

### Expected types and written contracts

Parameter and result types can still come from the expected callable type. Once those types
and body operations are resolved, the expected call capabilities constrain compatibility.
Use the ordinary first-order widening rules. A `many` literal can fill a `once` slot and a
reading literal can fill a `var` slot. A consuming literal cannot fill a `many` slot, even
if the receiving function happens to call it only once. The capability of a binding or
field with a written type remains the one that type exposes.

If overloaded contexts remain possible, check each viable candidate against the body and
its inferred capabilities. Use the existing overload rules to select a candidate. If those
rules leave different viable interpretations, require a type annotation or a qualifier that
resolves the ambiguity. The count of calls observed elsewhere is not evidence that a
particular literal is safe to invoke repeatedly, and the number of times a function calls
a parameter does not determine the API contract it intends to promise.

Private definitions and local expressions can use ordinary type inference where it already
determines a type. An API must still state its public callable types under the existing
public signature rules. A written type states the capability it exposes, including when
the bare type spells *many* and *reading*. A local literal in the body of a public
function still infers its own capabilities. This RFC adds no `many` keyword.

When a literal names `once` or `var` explicitly, the primary proposal keeps the
existing meaning of the written qualifier on that literal. It remains an error to
write a contract that requires stronger capabilities than the body supports.
Conversion to an expected type uses widening, including when a literal already
has a written qualifier.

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
    let tick := [&var count] || { count += 1; count }; // many, var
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

## 2. Named capture initializers

A capture list item may be `name = expression`. The item evaluates the expression once
when creating the closure and binds its result as an owned capture named `name`.
Evaluate captures in written order. Initializers resolve in the enclosing scope,
including an outer binding of the same name. The new name is visible to the closure body.
It is not visible to sibling initializers, even ones written later.

The expression follows ordinary type, ownership, borrow and effect rules.
A reference result captures that reference value, so normal dereference and borrow
rules apply when the closure uses it. The existing `[&x]` and `[&var x]` forms still give
their direct access to an enclosing binding. A failed initialization, or control flow out of
an initializer, follows the enclosing expression's ordinary rules. No callable is created
unless its capture initialization finishes.

Capture names in a list must be distinct and satisfy the existing capture-name rules.
An explicit capture list remains exhaustive for **free local uses in the body**.
An outer local used only to compute a capture initializer needs no second capture.
When a nested closure's initializer accesses an enclosing closure's environment, that
access is part of the enclosing closure's own body for its capture and capability analysis.

```metel
let source := "log".to_string();
let prefix_len := [snapshot = source.clone()] || { snapshot.len() };
assert(prefix_len() == 3);
assert(source == "log");                              // Clone ran at creation
```

```metel
let request := .{ .title = "title".to_string(), .size = 5 };
let size := [length = request.size] || { length };
let consume_title := [title = request.title] || { title };  // once
assert(size() == 5);
assert(consume_title() == "title");
```

`[x = x.clone()]` keeps the inner name `x` during migration. The existing spelling
`[x.clone()]` receives a targeted diagnostic suggesting that replacement.
An ordinary temporary remains an equivalent way to express a single initialized capture
when it can be introduced at the same evaluation point.

## 3. Relationship to other RFCs

- [RFC-0050](../4-implemented/rfc-0050-closure-capture-lists.md) and
  [RFC-0157](../4-implemented/rfc-0157-copy-and-clone-model-re-analysis.md) supply explicit
  capture lists and capture ownership. This proposal replaces the dedicated clone form.
  A bare capture still copies a `Copy` value and moves other owned values.
- [RFC-0134](../4-implemented/rfc-0134-closure-call-capability.md) and
  [RFC-0153](../4-implemented/rfc-0153-closure-mutation-axis.md) supply the two call axes.
  This proposal changes when they must be written on literals. Existing
  [first-order widening](../4-implemented/rfc-0152-function-type-multiplicity-widening.md)
  still applies. [RFC-0155](rfc-0155-higher-order-function-type-multiplicity-variance.md)
  owns widening inside higher-order types.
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
  same inference. In a capture initializer, the exit belongs to the enclosing context.
- [RFC-0194](rfc-0194-linear-closures-and-captures.md) owns the obligation to call a
  linear closure. A named capture that owns a linear result is subject to that rule
  just like a bare owned capture. Inferring an affine `once` capability adds no
  exactly-once obligation. [RFC-0197](rfc-0197-generic-closures.md) owns generic closure
  literals, and this proposal adds no inferred let-polymorphism
  ([RFC-0196](../4-implemented/rfc-0196-remove-inferred-let-polymorphism.md)).
- [RFC-0245](../0-draft/rfc-0245-effect-rows-and-marker-effects.md) owns effect tracking.
  Effects of computing a capture belong to closure creation. Effects of the closure
  body belong to invocation.

## Alternatives

**Keep the current defaults and improve the fix-it.** This keeps capability spelling
visible on every untyped consuming or mutating literal at the cost of writing information
the compiler already has. It also keeps the difference between a local binding and a
typed position.

**Infer the capture mode as well.** Choosing among move, borrow and clone can alter source
availability, borrow lifetimes or when code runs. The capture list continues to state those
choices explicitly. Capability inference follows after those choices.

**Keep clone as dedicated syntax.** The current shorthand is shorter for a same-name
capture. A named initializer makes the captured name and evaluation explicit and covers the
existing case with ordinary expressions.

## Open questions

1. **Explicit literal qualifiers.** Keep today's explicitly requested `once` or `var`
   behavior on literals, as proposed, or make these qualifiers solely a written contract
   that widens an independently inferred intrinsic capability? Review an explicitly
   `once` reusable body and an explicitly `var` reading body through both their original
   binding and a widened slot.
2. **Clone capture migration.** Remove `[x.clone()]` with a targeted diagnostic, as
   proposed, or keep it temporarily as documented sugar for `[x = x.clone()]`?
3. **Contextual overloads.** Can the existing overload order select a different outcome
   when a literal is factored into a local, after accounting for the local losing expected
   parameter or result types? Review an example in which two callable contracts are
   viable and annotation is the only distinguishing evidence.

## Decision

**Outcome:** Pending review.
