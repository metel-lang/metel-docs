---
id: GAP-DECLARATIONS-008
title: "Consuming calls, upcasting and Copy exist only for callable objects"
summary: "An aspect object of any other aspect cannot have a by-value method, convert to a super-aspect object or be Copy."
scope: "reference/spec/declarations/aspects/dyn-aspect.md#spec.declarations.aspects.dyn-aspect.legality-2"
owner: language
discovered_by: "language owner, design review of the callable aspects, 2026-12-03"
disposition: known
rfc: RFC-0252
review: null
---
## Gap

The callable aspects have object rules of their own for a consuming call, upcasting to a super-aspect and Copy. Other aspects have none of them, no aspect object is an extend target, callable ones included, and the language has no general existential that would give any of these.

## Impact

A user aspect with a by-value method cannot be erased, and an object of any other aspect cannot be narrowed to a super-aspect or copied.

## Affects

- `spec.declarations.aspects.dyn-aspect.legality-2`
- `RFC-0252`

## Resolution

No design is proposed. RFC-0252, which covers existential packages, owns the general form.
