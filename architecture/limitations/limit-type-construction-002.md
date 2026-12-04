---
id: LIMIT-TYPE-CONSTRUCTION-002
title: "Overload sets are not exportable across modules"
summary: "Overload sets are seeded by two different mechanisms; exporting them across modules (METEL-188) is future work."
scope: "architecture/spec/type-construction.md#type-construction"
owner: metel-frontend
discovered_by: "ADR-0038"
disposition: planned
tracked_by: metel-core#2344
review: null
---

## Limitation

An "exportable overload sets" mechanism — overloads carried in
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

Planned: overloading of free functions is removed (metel-core#2112, decided 2026-12-04), and this limitation goes with it
(metel-core#2344). RFC-0128, which covered exportable overload sets, is refused.
