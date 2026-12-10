---
id: LIMIT-MOVE-CHECK-001
title: "Closure move-check is always-on while general move-check stays opt-in"
summary: "Resolved: the general move checker is on by default too (metel-core#267), so both run unless `--no-move-check` is given."
scope: "architecture/spec/move-check.md#move-check"
owner: metel-frontend
discovered_by: "ADR-0052 §1"
disposition: resolved
review: null
---

## Limitation

v0.13.0's closure-specific move checks run unconditionally, while the
general move checker (`--move-check`, `arch.move-check.requirement-1`)
stays opt-in and off by default. ADR-0052 §1 names this explicitly as "a
temporary asymmetry," recorded so a future default-on migration (`#267`)
treats the closure checks as already-unconditional rather than something
that still needs enabling.

## Impact

A reader auditing "is move-checking on for this code" gets two different
answers depending on whether the code path involves closure captures or
not, until `#267` unifies the default.

## Affects

- `arch.move-check.requirement-1`

## Resolution

Resolved under `metel-core#267`: the general move checker is on by default, as the closure
checks already were. `--no-move-check` turns the general checker off; the closure checks
still run, as part of type checking.
