---
id: GAP-FUNCTIONS-013
title: "A user callable cannot be borrowed exclusively as a function type"
summary: "A user callable is passed as a written function type by value or behind a shared reference, never behind an exclusive one."
scope: "reference/spec/functions/callable-types.md#spec.functions.callable-types.legality-10"
owner: language
discovered_by: "adversarial review of RFC-0161 and RFC-0232, 2026-12-03"
disposition: known
rfc: RFC-0274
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

RFC-0274 (accepted 2026-12-30, not yet integrated) section 5 gives a separate type for a borrow of one hidden type.
