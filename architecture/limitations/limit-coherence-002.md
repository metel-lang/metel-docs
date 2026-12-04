---
id: LIMIT-COHERENCE-002
title: "An impl of a super-aspect may have stronger conditions than the impl that needs it"
summary: "`extend<T> W<T>: B` is accepted although the required `A` is only implemented for `T: Copy`."
scope: "architecture/spec/coherence.md#coherence"
owner: metel-frontend
discovered_by: "metel-core#2318"
disposition: accepted
review: "when the new compiler pipeline implements aspect selection"
---

## Limitation

An `extend T: B` needs an impl of every super-aspect of `B`. The compiler checks that such an impl exists, and not that its
conditions follow from the conditions of the impl of `B`.

## Impact

A bound on `B` promises an impl of `A` that some types do not have. Calling a method of `A` through it stops with `I0010`.

## Affects

- `spec.declarations.aspects.super-aspects.legality-3`

## Resolution

Deferred by the language owner on 2026-12-04 (metel-core#2318). The new compiler pipeline decides it with one rule for how a bound is
proved. A fixture skipped with `pending: #2318` records the expected error.
