---
id: GAP-FUNCTIONS-003
title: "Written function types are move-only, with no `copy` qualifier or `Erased` state yet"
summary: "RESOLVED: RFC-0219 added `copy fun(T): U`, and RFC-0232 says that a bare function type is a callable object without `Copy`, so no separate state is needed."
scope: "reference/spec/functions/first-class-functions.md"
owner: language
discovered_by: "metel-core#1235 records pass over the limit-phrasing lint of `reference/spec/functions/index.md`"
disposition: resolved
review: null
---

## Gap

**Resolved.** A written function type was always move-only. There was no `copy fun(T): U` to ask for a copyable callable, and
RFC-0163 planned a separate "capability unknown" state for the bare form.

## Impact

None remaining.

## Affects

- `RFC-0219`
- `RFC-0232`

## Resolution

Resolved 2026-12-04. RFC-0219 (implemented) added the `copy` qualifier. RFC-0232 (integrated) says that a bare function type is
`dyn Call` with no `Copy`, which is the state RFC-0163 described. RFC-0163 is superseded by both.
