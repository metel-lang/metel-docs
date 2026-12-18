---
id: GAP-MODULES-001
title: "Module graphs may not be cyclic, so modules cannot be mutually dependent"
summary: "A circular import is a compile error, so two modules cannot depend on each other."
scope: "reference/spec/modules/module-graph.md#spec.modules.module-graph-loading.legality-2"
owner: language
discovered_by: "metel-core#1211 limitation analysis; re-sorting LIMIT-EVALUATION-002 under ADR-0057"
disposition: resolved
review: null
---

## Gap

A circular import is a compile error (`circular module dependency`, with the
full import chain), and so is a `root::` or `super::` path to an item of a module that depends on the
current one. Two modules therefore cannot call each other's functions:
mutual recursion across a module boundary is not expressible, and a cycle
must be broken by moving the shared definitions into a third module.

## Impact

Programs that would naturally express mutually recursive modules must
restructure them. This is a specified property of the module system, not an
implementation shortfall.

## Affects

- `spec.modules.module-graph-loading.legality-2`
- `LIMIT-EVALUATION-002`
- `RFC-0294`

## Resolution

Resolved by RFC-0294 (`3-integrated`): imports may form cycles (`spec.modules.circular-imports.legality-1`), and only evaluation must be acyclic (`spec.modules.checking-order.legality-2`). The current interpreter still rejects a circular graph; that is the implementation's, tracked by metel-core#2567 and the `Pending` marker on the rule, with the fixture `module_loading/a_circular_module_graph_loads` skipped until it lands.
