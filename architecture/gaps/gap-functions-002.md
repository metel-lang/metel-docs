---
id: GAP-FUNCTIONS-002
title: "Callable objects (`dyn Call`) do not exist yet"
summary: "Function types implement the callable aspects, but the aspects are not object-safe, so `dyn Call`, `dyn CallMut` and `dyn CallOnce` cannot be written."
scope: "reference/spec/functions/first-class-functions.md"
owner: language
discovered_by: "metel-core#1235 records pass over the limit-phrasing lint of `reference/spec/declarations/index.md`"
disposition: planned
tracked_by: metel-core#2287
rfc: RFC-0232
review: null
---

## Gap

Written function types implement `CallOnce`, `CallMut` and `Call` (RFC-0161 Phase A), so a generic bound names them. The aspects are not object-safe yet: `dyn Call<A, R>` and the other callable objects cannot be written, and a written function type is still a type former of its own rather than such an object.

## Impact

A callable of unknown concrete type is held only as a written function type; a user callable type cannot be stored in one.

## Affects

- `RFC-0232`

## Resolution

Planned, tracked as metel-core#2287 (RFC-0232, RFC-0161 Phase B).
