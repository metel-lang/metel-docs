---
id: GAP-FUNCTIONS-011
title: "A callable value promises no omitted arguments"
summary: "A default cannot be requested through a function value or a callable bound; defaults belong to direct calls."
scope: "reference/spec/functions/callable-types.md#spec.functions.callable-types.legality-1"
owner: language
discovered_by: "language owner, design review of the callable aspects, 2026-12-03"
disposition: planned
rfc: RFC-0265
tracked_by: metel-core#2274
relates: "GAP-FUNCTIONS-009 (about the number of signatures, not omitted arguments); GAP-FUNCTIONS-002 (about the callable aspect not existing yet); GAP-FUNCTIONS-008 (about weaker implementations on user types)"
review: null
---
## Gap

A written function type and a callable bound state the full argument row only. No aspect says which arguments a callable value can fill by default, so a call through one supplies every argument.

## Impact

Code that selects or stores a function value supplies every argument, or wraps the call in an adapter with a shorter signature.

## Affects

- `spec.functions.callable-types.legality-1`
- `RFC-0265`

## Resolution

With RFC-0248, a function value with its defaults applied is a closure around a direct call,
`|host| connect(host, ..)` (section 4). One value callable both with and without its defaults is planned through RFC-0265 (metel-core#2274), which
is reopened to reconcile its design with the three callable aspects and is not scheduled.
