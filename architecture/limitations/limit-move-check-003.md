---
id: LIMIT-MOVE-CHECK-003
title: "A passing move check is an analysis, not yet a guarantee at run time"
summary: "Move checking is on by default, but the run time still copies values, two analyses disagree on a few programs, and patterns do not yet consume their scrutinee."
scope: "architecture/spec/move-check.md#move-check"
owner: metel-frontend
discovered_by: "metel-core#267 (switching move checking on by default), with the One ownership analysis scoping (metel-core#2456)"
disposition: known
review: "revisit when v0.18.0's Runtime value semantics, Drop and partial moves, and One ownership analysis land"
---

## Limitation

Since metel-core#267 the move checker runs on every program unless `--no-move-check` is
given. It ships as an analysis: a program it rejects reads a value after moving it, but what
a passing program is guaranteed has known gaps.

1. **Values are still copied at run time** (metel-core#277). The evaluator duplicates a value
   wherever it is read, so a move is checked but not performed: a moved-from binding still
   holds a copy, and no destructor runs at the end of an owner's life (metel-core#261).
2. **Two analyses check moves, and they disagree on a few programs** (metel-core#2457). A
   non-generic body is checked over the typed AST; a generic body over its lowered abstract
   body (ADR-0063). Measured over the fixture corpus, the abstract analysis rejects four
   programs the typed checker accepts and misses two violations the typed checker reports,
   so the same construct can be accepted in a generic body and rejected in a plain one, or
   the reverse.
3. **A destructuring pattern leaves its scrutinee partially moved** (metel-core#1843). The
   spec says a pattern consumes the whole scrutinee; the checker still lets the fields a
   pattern skipped be used afterwards, and reports a later use as a partial move.
4. **Reading a `List` element copies it** (metel-core#2439). `List` access returns a copy of a
   non-`Copy` element, which the move checker cannot see.

## Impact

A program the checker accepts can depend on a copy that a later release removes (1, 4), can
use a field the spec says is gone (3), or can contain a violation that only one of the two
analyses reports (2). The language rules do not change; the implementation catches up to
them.

## Affects

- `arch.move-check.requirement-1`

## Resolution

None yet. Planned for v0.18.0: Runtime value semantics (metel-core#277), Drop and partial
moves (metel-core#261, metel-core#1843), One ownership analysis (metel-core#2456,
metel-core#2457). metel-core#2439 waits for borrowed element access (Origins and stored
references).
