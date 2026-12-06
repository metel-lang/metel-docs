---
id: LIMIT-TYPE-CONSTRUCTION-002
title: "Overload sets are not exportable across modules"
summary: "RESOLVED: overloading of free functions is removed, and overload sets with it."
scope: "architecture/spec/type-construction.md#type-construction"
owner: metel-frontend
discovered_by: "ADR-0038"
disposition: resolved
review: null
---

## Limitation

**Resolved.** An "exportable overload sets" mechanism — overloads carried in
`GlobalExports`, resolved through ordinary imports like any other
declaration — is future work, not scheduled. Today the graph-import
path and the single-program path (which performs no imports) seed overload
sets through two different mechanisms rather than one shared one, because
the shared mechanism doesn't exist yet.

## Impact

A module cannot re-export or extend another module's overload set through
an ordinary import; only the declaring module's own resolution can dispatch
into it by `SymbolId`.

## Affects

- `arch.type-construction.requirement-1` (`GlobalExports`)
- `arch.name-resolution.requirement-1` (`SymbolId` assignment for
  overloaded declarations)
- `GAP-FUNCTIONS-001` (overloading is not specified in the Language Spec)

## Resolution

Resolved 2026-12-05: overloading of free functions is removed (metel-core#2112, metel-core#2344, done in
metel-core#2350), so there are no overload sets to export. RFC-0128, which covered exportable overload sets, is refused.
