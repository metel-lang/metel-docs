---
id: GAP-FUNCTIONS-012
title: "A closure has no type of its own"
summary: "A closure literal has its written function type; no type distinguishes one literal from another."
scope: "reference/spec/functions/callable-types.md#spec.functions.callable-types.legality-4"
owner: language
discovered_by: "adversarial review of RFC-0161 and RFC-0232, 2026-12-03"
disposition: known
rfc: RFC-0275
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

RFC-0275 (accepted 2026-12-30, not yet integrated), on closure types of their own and their names, owns the question.
