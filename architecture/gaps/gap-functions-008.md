---
id: GAP-FUNCTIONS-008
title: "A user type writes each callable level by hand, and nothing makes them agree"
summary: "A type that implements Call also writes CallMut and CallOnce; no rule or generator keeps the three methods consistent."
scope: "reference/spec/functions/callable-types.md#spec.functions.callable-types.legality-1"
owner: language
discovered_by: "language owner, design review of the callable aspects, 2026-12-03"
disposition: planned
rfc: RFC-0238
tracked_by: metel-core#2158
review: null
---
## Gap

The callable aspects require one another, and only closures and named functions get the weaker implementations from the compiler. A user type writes every level it supports, and a wrapper writes three conditional implementations. The language has no way to derive the weaker implementations from the strongest, and does not check that their behaviour matches.

## Impact

An author of a callable type or wrapper writes up to three implementations, usually forwarding by hand.

## Affects

- `spec.functions.callable-types.legality-1`
- `RFC-0238`
- `RFC-0094`

## Resolution

Planned through RFC-0238 (derivation registration, metel-core#2158), with RFC-0094 for emitting more than one implementation.
