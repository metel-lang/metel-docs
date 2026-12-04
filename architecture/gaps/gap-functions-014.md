---
id: GAP-FUNCTIONS-014
title: "A result type is not inferred from a callable bound"
summary: "A generic function whose result type appears only in a callable bound needs the result annotated at each call."
scope: "reference/spec/functions/callable-types.md#spec.functions.callable-types.legality-14"
owner: language
discovered_by: "integration check of RFC-0161 against RFC-0228, 2026-12-03"
disposition: known
rfc: RFC-0269
review: null
---
## Gap

RFC-0228 does not determine an aspect argument from the implementations a type has, even when it has one. A result type that a generic function names only in a callable bound and in its return is therefore unresolved at a call without an annotation. A parameter of a written function type infers it.

## Impact

A call such as `apply(offset, 1)` is `T0002` until its result is annotated, although the argument's type has one callable signature. Passing a written function type to a parameter of a written type is unaffected.

## Affects

- `spec.functions.callable-types.legality-14`
- `RFC-0269`

## Resolution

No design is accepted. RFC-0269 (draft), which lets an aspect mark its result as determined by the implementing type and the other arguments, owns the question.
