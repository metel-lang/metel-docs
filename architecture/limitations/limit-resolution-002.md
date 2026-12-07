---
id: LIMIT-RESOLUTION-002
title: "Inference-time type lookup falls back to a name-approximate, cross-module search"
summary: "Inference falls back to a name-based, cross-module type lookup where the declaration id is missing, which can confuse same-named types."
scope: "architecture/spec/resolution.md#resolution"
owner: metel-frontend
discovered_by: "metel-core#1216 limitation analysis; `type_engine/mod.rs` `resolve_type_key_broad`"
disposition: accepted
review: "when the new compiler pipeline replaces the type checker"
---

## Limitation

The typed IR does not carry a declaration's `SymbolId` on every type spelling
that inference and the checks around it see. Where a value's `Type::Named`
spelling has no reliable module context (for example a value that arrived
through a function return), `TypeDefinitionRegistry::resolve_type_key_broad`
accepts "a bare declared name from *any* module" as a last resort. About
twenty call sites use it: field access and visibility checks, enum info,
method and scheme lookup, and constraint-solving hooks. Its own comment says
this is the pre-#1060 name-keyed behaviour, kept "until the id rides on the
typed node" and cites `metel-core#1052`, which is now closed; the id has not
yet been threaded through these sites.

## Impact

Two modules that declare a type with the same name can be confused. Reproduced
against current `develop`: with `a::Item { x }` and `b::Item { y }`, field
access on a value returned from `a::make()` fails with `T0003` (`no field `x`
on `Item``) once `b` is also imported, while the same program passes when only
`a` is imported. That symptom (`metel-core#1222`) was fixed by `metel-core#1258`; carrying the declaration
id on the typed IR's type spellings (`metel-core#2093`) was closed as not planned on 2026-12-04.

This does not contradict `arch.resolution.requirement-1`, which is scoped to
phases *after* inference has solved a body and the resolution is frozen; the
fallback lives in the inference-time registry, before that freeze.

## Affects

- `arch.resolution.requirement-1`
- [`metel-frontend/src/pipeline/type_checking/type_engine/mod.rs::resolve_type_key_broad`](https://github.com/metel-lang/metel-core/blob/c6ec0b2359501dc4cf81a2dcc33793e0b173b7e6/metel-frontend/src/pipeline/type_checking/type_engine/mod.rs#L4335)

<!-- limit.py:markers:start -->
- [`metel-frontend/src/pipeline/type_checking/type_engine/mod.rs::resolve_type_key_broad`](https://github.com/metel-lang/metel-core/blob/c6ec0b2359501dc4cf81a2dcc33793e0b173b7e6/metel-frontend/src/pipeline/type_checking/type_engine/mod.rs#L4334)
<!-- limit.py:markers:end -->

## Resolution

Accepted 2026-12-04: not planned in the current type checker, which the new compiler pipeline replaces.
Carrying the declaration id on the typed IR's type spellings, and removing `resolve_type_key_broad` (still
used at 28 sites), is the fix there.
