---
id: GAP-FUNCTIONS-013
title: "A user callable cannot be borrowed exclusively as a function type"
summary: "RESOLVED: RFC-0274 (integrated 2026-12-30) separates a view of one hidden value, `&var Dyn<A>`, from a slot, `&var Box<Dyn<A>>`, and RFC-0275 makes `&var fun(..)` a view."
scope: "reference/spec/functions/callable-types.md#spec.functions.callable-types.legality-10"
owner: language
discovered_by: "adversarial review of RFC-0161 and RFC-0232, 2026-12-03"
disposition: resolved
review: null
---
## Gap

An exclusive reference to a written function type must refer to a slot of that type so that assigning through it stays legal. A value of a user type that implements a callable aspect therefore cannot be lent exclusively where a function type is expected.

## Impact

A user callable that must be mutated through a function-typed parameter is moved in and returned, or the parameter is written as a generic `F: CallMut` bound instead.

## Affects

- `spec.functions.callable-types.legality-10`
- `RFC-0274`

## Resolution

Resolved 2026-12-30: RFC-0274 and RFC-0275 reached `3-integrated` (spec text in
`reference/spec/types/existentials.md#spec.types.existentials.conversions.legality-1` and
`reference/spec/functions/callable-types.md#spec.functions.callable-types.legality-10`). The implementation is
metel-core#2554 and metel-core#2638.
