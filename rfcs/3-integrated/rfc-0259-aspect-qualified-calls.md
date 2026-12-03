---
id: rfc-0259
title: "Aspect-qualified calls"
date: '2026-11-27'
status: integrated
updated: '2026-12-03'
tracking: 'https://github.com/metel-lang/metel-core/issues/2275'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2278'
impl_status: not-started
---

> **Status — under review (2026-12-03).** Scheduled for design review in the v0.17.0 Function types stage (metel-core#2275). Review the receiver-first spelling and the parser check in the Parsing section. RFC-0228 holds without this form: unqualified calls with several applicable impls stay `T0013`, and a bound that names the instantiated aspect already selects one.

> **Status — accepted (2026-12-03).** Accepted by the language owner (2026-12-03)

> **Status — integrated (2026-12-03).** Integrated into reference/spec/functions/aspect-qualified-calls.md; every rule carries a Planned marker until the qualified call lands

## Summary

A caller can explicitly select the instantiated aspect that supplies a receiver
method. RFC-0228 calls for an explicit qualified form in the first release. This proposal
owns that form. Expected-type method selection remains separate.

## Motivation

A type can implement both `Conv<i64>` and `Conv<String>`. RFC-0228 allows a
call through a bound to select the exact implementation, but a direct call
through a receiver with both implementations is ambiguous:

```metel
fun as_int<T: Conv<i64>>(value: &T) -> i64 {
    value.conv()                  // fine: the bound names `Conv<i64>`
}

fun direct(item: &L) -> i64 {
    item.conv()                   // T0013: `L` implements `Conv<i64>` and `Conv<String>`
}
```

Today the only way out of the second case is a helper function with a bound, such as
`as_int`. An explicit call form would let a caller name the same aspect identity
without introducing a helper for each method.

## Proposed semantics

A qualified call writes the receiver first, then the aspect path and method.
Type arguments on the aspect name select the aspect instance. The method can
take its own explicit type arguments in the ordinary method argument slot.

```metel
let n := item.Conv<i64>::conv();
let s := item.Conv<String>::conv();
counter.Increment::inc();
```

The qualifier may use an aspect name in scope or a module-qualified path.
Both resolve in the caller's scope under ordinary path and visibility rules.
An imported name or alias and a module path select the same aspect when they
resolve to the same declaration.

```metel
import conversions::Conv;

item.Conv<i64>::conv();
item.conversions::Conv<i64>::conv();
```

The qualified path ends in a method call. In
`item.conversions::Conv<String>::conv().trim()`, the qualifier applies only
to `conv()`.

Qualification applies to this call only. The receiver follows the same implicit
borrowing and move rules as an ordinary dot call. For a concrete receiver, the checker selects the
applicable implementation of the named instantiated aspect under the ordinary
coherence and visibility rules. For a generic receiver, the current bounds must
entail that aspect instance. A receiver with both bounds can therefore select
one explicitly. The qualifier selects only the named aspect and its method,
including any default implementation supplied by that aspect.

The method retains its declared receiver access and ordinary ownership,
argument-binding, and effect rules. For a method with a defaulted parameter,
its aspect declaration supplies the default under RFC-0248. An explicit call
cannot supply an implementation excluded by ordinary accessibility, an unmet
bound, or an invalid receiver. The expected result type checks the selected
call as usual, while the qualifier determines the aspect identity.

## Scope and alternatives

- `Conv<i64>::conv(&item)` puts the aspect first and writes the receiver and
  its borrow explicitly.
- `<Item as Conv<i64>>::conv(&item)` also fixes the implementing type. With the
  chosen form, annotate the receiver expression separately when its type needs
  to be supplied.
- `item.conv() using Conv<i64>` puts the qualifier after the call and needs a
  rule for how it attaches in a chain.
- Calling through a bound remains available under RFC-0228.

RFC-0127 owns receiverless associated functions. RFC-0250 owns selecting a
named provider at an implementation grant. This RFC covers selection at a call
site. Associated-type projection syntax and general explicit-receiver calls to
inherent methods are separate topics.

## Parsing

Metel normally writes explicit type arguments in expression paths with `::<`
to distinguish them from comparisons. The receiver-first syntax proposes bare
`<...>` on the aspect segment. During integration, verify that the parser can
recognize the full qualified call, including the final `::method(...)`, without
changing the parse of ordinary comparisons or generic method calls.

## Erased receivers

Qualified calls on owned and borrowed aspect objects are supported in the
first release. The named aspect instance and method must be present in the
object's retained evidence. This includes evidence for required super-aspects.
The call uses that evidence directly. Naming an aspect that the hidden
concrete type implements does not make it available through the object. A
method excluded from the erased interface remains unavailable, and the usual
receiver access rules apply.

```metel
fun read(value: &dyn Conv<i64>) -> i64 {
    value.Conv<i64>::conv()
    // value.Conv<String>::conv() would be rejected.
}
```

## Decision

**Design resolutions.** Use receiver-first qualification with ordinary dot-call
receiver passing. Allow aspect names in scope and module-qualified paths.
Include erased receivers using their retained evidence.

**Outcome:** Accepted (language owner, 2026-12-03). Receiver-first qualification,
`item.Conv<i64>::conv()`, with aspect names in scope or module-qualified paths and erased receivers
through their retained evidence. The parser check in the Parsing section is part of integration.
