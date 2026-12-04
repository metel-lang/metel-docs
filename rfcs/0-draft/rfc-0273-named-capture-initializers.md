---
id: rfc-0273
title: "Named Capture Initializers"
date: '2026-12-04'
status: draft
bucket: addition
---

> **Status — draft (2026-12-04).** Split from [RFC-0262](../1-under-review/rfc-0262-inferred-closure-capabilities-and-named-capture-initializers.md),
> formerly its section 2. Not planned for a release.

## Summary

Allow a capture to bind the result of an ordinary expression at creation time.
`[snapshot = source.clone()]` replaces the special `[source.clone()]` capture form.
The same syntax can capture a projection or a computed value.

## Motivation

Capture lists make ownership choices visible. Their dedicated `[x.clone()]` form resembles
an expression, yet only that one call shape is legal. An initialized capture can use
ordinary expression typing and expose the name of the captured value to the reader.

## Proposal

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

## Relationship to other RFCs

- [RFC-0050](../4-implemented/rfc-0050-closure-capture-lists.md) and
  [RFC-0157](../4-implemented/rfc-0157-copy-and-clone-model-re-analysis.md) supply explicit
  capture lists and capture ownership. This proposal replaces the dedicated clone form.
- RFC-0262 infers `once` and `var` from the captures and the body. A named capture is an owned capture like any other.
- [RFC-0164](../1-under-review/rfc-0164-mutating-closures-with-a-propagating-are-call-once.md) owns an escaping `?`.
  In a capture initializer, the exit belongs to the enclosing context.
- [RFC-0194](../1-under-review/rfc-0194-linear-closures-and-captures.md) owns the obligation to call a linear closure.
  A named capture that owns a linear result is subject to that rule just like a bare owned capture.
- [RFC-0245](rfc-0245-effect-rows-and-marker-effects.md) owns effect tracking.
  Effects of computing a capture belong to closure creation.

## Alternatives

**Keep clone as dedicated syntax.** The current shorthand is shorter for a same-name
capture. A named initializer makes the captured name and evaluation explicit and covers the
existing case with ordinary expressions.

## Open questions

1. **Clone capture migration.** Remove `[x.clone()]` with a targeted diagnostic, as
   proposed, or keep it temporarily as documented sugar for `[x = x.clone()]`?

## Decision

**Outcome:** Pending review.
