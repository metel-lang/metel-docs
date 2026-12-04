---
id: LIMIT-TYPE-INFERENCE-015
title: "A bound argument that only a conditional impl can determine is not checked"
summary: "If nothing else in a call fixes an argument of a bound, and the type has a generic or conditional impl, the bound is not checked at the call."
scope: "architecture/spec/type-inference.md#type-inference"
owner: metel-frontend
discovered_by: "metel-core#2327"
disposition: accepted
review: "when the new compiler pipeline implements aspect selection"
---

## Limitation

A bound can have an argument that nothing else in the call fixes, such as `R` in `F: CallOnce<A, R>`. For plain impls,
aspect objects and function values the compiler looks through the list of impls and reports `T0012` if none fits. For a
generic or conditional impl, such as `extend<..A, R, F: Call<A, R>> L<F>: CallOnce<A, R>`, it does not, and accepts the call.

## Impact

An invalid call is accepted and stops with `I0010` when it runs. No case is known that runs with a wrong result.

## Affects

- `spec.declarations.aspects.aspect-bounds-on-function-type-parameters.legality-7`

## Resolution

Deferred by the language owner on 2026-12-04 (metel-core#2327). The new compiler pipeline decides it with one rule for how a bound is
proved. A fixture skipped with `pending: #2327` records the expected error.
