---
id: GAP-FUNCTIONS-010
title: "When a called once object destroys its value is not settled"
summary: "Calling a once object consumes it statically; whether a reusable value inside is destroyed at the call or at scope exit is unspecified."
scope: "reference/spec/functions/callable-types.md#spec.functions.callable-types.legality-9"
owner: language
discovered_by: "language owner, design review of the callable aspects, 2026-12-03"
disposition: known
review: null
---
## Gap

A once slot may hold a value that could be called repeatedly. The call consumes the object, and the time at which the hidden value is destroyed is not stated. The difference is observable once destructors run.

## Impact

No program can observe the difference until destructors run; afterwards the order of cleanup around such a call is unspecified.

## Affects

- `spec.functions.callable-types.legality-9`
- `RFC-0071`

## Resolution

No design is proposed. RFC-0071 (integrated), which owns ownership and drop order, holds the question, so settling it is an amendment to RFC-0071. It becomes observable when destructors run.
