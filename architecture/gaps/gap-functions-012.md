---
id: GAP-FUNCTIONS-012
title: "A closure has no type of its own"
summary: "RESOLVED: RFC-0275 (integrated 2026-12-30) gives every closure literal an environment type of its own, whose fields are its captures."
scope: "reference/spec/functions/callable-types.md#spec.functions.callable-types.legality-4"
owner: language
discovered_by: "adversarial review of RFC-0161 and RFC-0232, 2026-12-03"
disposition: resolved
review: null
---
## Gap

Two literals with the same qualifiers and signature share one type, so a bound or a generic parameter cannot keep what is particular to one literal, and no aspect can be implemented for it. Distinct types need a rule for the common type of reassignments and branches that keeps Copy.

## Impact

An author who needs a callable with its own aspects or a nameable identity declares a struct and implements the callable aspects by hand.

## Affects

- `spec.functions.callable-types.legality-4`
- `RFC-0275`

## Resolution

Resolved 2026-12-30: RFC-0275 reached `3-integrated` (spec text in
`reference/spec/functions/closures/environments.md#spec.functions.closures.legality-39` and
`reference/spec/functions/callable-types.md#spec.functions.callable-types.legality-4`). The implementation is
metel-core#2638; naming an environment is metel-core#2635.
