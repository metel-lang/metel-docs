---
id: GAP-MODULES-003
title: "Top-level `let` and `var` bindings cannot be exported"
summary: "A top-level `let` or `var` is always module-private; there are no public value exports."
scope: "reference/spec/modules/visibility.md#visibility"
owner: language
discovered_by: "metel-core#1235 records pass over the limit-phrasing lint of `reference/spec/modules/index.md`"
disposition: resolved
review: null
---

## Gap

`pub` is valid on `struct`, `enum`, `fun` and `aspect` declarations. A top-level `let` or `var` binding is always module-private, so a module cannot export a constant or a mutable value; public value exports are not supported in the current version.

## Impact

A module cannot export a top-level value binding.

## Affects

- `spec.modules.visibility.legality-1`
- `RFC-0297`

## Resolution

Resolved by RFC-0297 (`3-integrated`): a module-level `let` is a typed constant, and `pub let` exports it (`spec.modules.visibility.legality-10`). A module-level `var` is not part of the language; mutable global state is RFC-0145's. The current interpreter still rejects `pub let`, tracked by metel-core#2568, with the fixture `module_semantics/a_public_constant_is_imported` skipped until it lands.
