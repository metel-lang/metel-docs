---
id: GAP-FUNCTIONS-009
title: "A type cannot be limited to one callable signature"
summary: "A type may implement a callable aspect at several signatures; a call that cannot choose between them is an ambiguity error."
scope: "reference/spec/functions/callable-types.md#spec.functions.callable-types.legality-2"
owner: language
discovered_by: "language owner, design review of the callable aspects, 2026-12-03"
disposition: known
rfc: RFC-0269
review: null
---
## Gap

Aspect arguments distinguish implementations, so nothing states that a callable type has a single signature. A wrapper over two callables whose connecting type is not determined is ambiguous, and no declaration lets an aspect rule that out.

## Impact

A library type may offer several signatures, and callers or wrappers over it meet an ambiguity error (`T0013`) and qualify the call.

## Affects

- `spec.functions.callable-types.legality-2`
- `RFC-0228`

## Resolution

RFC-0269 (draft) narrows it: aspect parameters that the type determines, so the callable aspects would mark their result. Limiting a type to one parameter list is not proposed. RFC-0228 (integrated), which distinguishes implementations by aspect arguments, states the rule this gap is about.
