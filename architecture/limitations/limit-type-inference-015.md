---
id: LIMIT-TYPE-INFERENCE-015
title: "Aspect arguments of a bound are not compared in generic definitions and struct constructions"
summary: "A generic function bounded by `Op<i64>` may pass its value where `Op<String>` is needed, and a struct with such a bound may be constructed."
scope: "architecture/spec/type-inference.md#type-inference"
owner: metel-frontend
discovered_by: "metel-core#2315"
disposition: accepted
review: "when the new compiler pipeline implements aspect selection"
---

## Limitation

The arguments of a bound are checked at a call with concrete types. They are not checked where one bound has to follow from
another inside a generic function, or where a struct with a bounded parameter is constructed. A function over `F: Op<i64>`
may therefore pass its value to a function over `F: Op<String>`.

## Impact

An invalid definition is accepted. Its first call stops with `I0010`. An invalid construction gives no error by itself.

## Affects

- `spec.declarations.aspects.aspect-bounds-on-function-type-parameters.legality-7`

## Resolution

Deferred by the language owner on 2026-12-04 (metel-core#2315). The new compiler pipeline decides it with one rule for how a bound is
proved. A fixture skipped with `pending: #2315` records the expected error.
