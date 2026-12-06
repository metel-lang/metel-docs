---
id: GAP-FUNCTIONS-002
title: "Callable objects (`dyn Call`) do not exist yet"
summary: "RESOLVED: `dyn Call`, `dyn CallMut` and `dyn CallOnce` are the written function types, and a user callable is stored in one (RFC-0232)."
scope: "reference/spec/functions/first-class-functions.md"
owner: language
discovered_by: "metel-core#1235 records pass over the limit-phrasing lint of `reference/spec/declarations/index.md`"
disposition: resolved
review: null
---

## Gap

**Resolved.** Written function types implement `CallOnce`, `CallMut` and `Call` (RFC-0161 Phase A), so a generic bound names them. The aspects are not object-safe yet: `dyn Call<A, R>` and the other callable objects cannot be written, and a written function type is still a type former of its own rather than such an object.

## Impact

None remaining: a written function type is the callable object, and a user callable type is stored in one.

## Affects

- `RFC-0232`

## Resolution

Resolved 2026-12-06 by metel-core#2366 (metel-core#2287, RFC-0232 and RFC-0161 Phase B): spec
`spec.functions.callable-types.legality-1` and `-5`. A callable object over a row parameter is tracked
separately, as metel-core#2364.
