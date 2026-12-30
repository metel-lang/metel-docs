---
id: GAP-DECLARATIONS-008
title: "Upcasting and Copy exist only for callable objects"
summary: "An aspect object of any other aspect cannot convert to a super-aspect object or be Copy."
scope: "reference/spec/declarations/aspects/dyn-aspect.md#spec.declarations.aspects.dyn-aspect.legality-2"
owner: language
discovered_by: "language owner, design review of the callable aspects, 2026-12-03"
disposition: known
rfc: RFC-0274
review: null
---
## Gap

The callable aspects have object rules of their own for upcasting to a super-aspect and Copy. Other aspects have neither, no aspect object is an extend target, callable ones included, and the language has no general existential that would give any of these.

## Impact

An object of any aspect but a callable one cannot be narrowed to a super-aspect or copied. Consuming calls are general since RFC-0285 (metel-core#2418).

## Affects

- `spec.declarations.aspects.dyn-aspect.legality-2`
- `RFC-0274`

## Resolution

RFC-0274 (accepted 2026-12-30), on existential types, owns the general form; it is not yet integrated.
