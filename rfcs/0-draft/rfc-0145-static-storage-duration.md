---
id: rfc-0145
title: "Static Storage Duration"
date: '2026-08-27'
status: draft
bucket: extended
---

> **Written 2026-08-27; revised 2026-12-17 (language owner)** against RFC-0294 and RFC-0297, which make module-level
> items declarations computed at compile time and leave mutable global state to this RFC. The first draft gave `static`
> a run-time initializer (eager or lazy, open), placed it in RFC-0143's `Heap`, and mutated it through `RcToken`
> brands. The revision keeps its core: one place for the whole program, no bare mutable form, mutation only through a
> cell. It drops the run-time initializer, the `Heap` dependency and `RcToken`.
>
> **Not part of the RFC-0095/0249/0294/0297 cluster.** It depends on shared cells (RFC-0281), which depend on brands
> (RFC-0076, RFC-0291) and existential types, and its lazy case on RFC-0199, which depends on a move-out primitive,
> RFC-0281's shared forcing and allocator placement. It lands when they do.

## Summary

`static X: T := expr;` declares one place for the whole program: one address, shared by every use. Its initial value
is computed at compile time, as every module-level value is (RFC-0297). `T` must be `Sync`, and the place is changed
only through a cell inside it (RFC-0281); there is no `static var`.

```metel
static HITS: Atomic<i64> := Atomic::new(0);
static CACHE: Mutex<List<String>> := Mutex::new(List::new());
static CONFIG: Lazy<Config> := Lazy::new(load_config);   // filled on first use, at run time (RFC-0199)

fun hit() -> i64 { HITS.fetch_add(1) }
```

---

## Motivation

RFC-0297 gives Metel module-level constants and no mutable globals. Two things need a place instead of a value:

1. **Shared mutable state** across the program: a counter, a registry, a cache.
2. **A value computed once at run time** (from a file, the environment, the clock) and then shared.

### A constant versus a place

| | `let` (RFC-0297) | `static` (this RFC) |
|---|---|---|
| What it is | a value; its address is not observable, and a use may read a copy | one location for the whole program |
| Compile-time code may read it | yes | no: it is run-time storage |
| Cells (interior mutability) | rejected, with a fix-it to `static` | allowed; the only way to change it |
| Type | any | `Sync` |
| Initializer | computed at compile time | computed at compile time |

This is Rust's split between `const` and `static`. Every language here that checks borrows or thread safety for
globals separates the two; Zig and Go have one form because they check neither.

---

## Proposal

1. **Declaration.** `static X: T := expr;` and `pub static X: T := expr;`, at module level only. It is imported and
   exported as any declaration.
2. **One place.** Every use of `X` names the same location; `&X` is always the same reference. A use reads it through
   `&`: `X` is a place of type `T` that can only be borrowed shared.
3. **Initializer at compile time.** As RFC-0297 rules for every module-level value: computed by the compile-time
   evaluator, with no code before `main`, so modules in an import cycle need no initialization order (RFC-0294).
   *(Replaces the first draft's open choice between eager and lazy run-time initializers.)*
4. **Storage.** The initial value is placed in static data, writable because the type contains cells. Allocations
   reachable from it are promoted to static blocks, never freed (RFC-0132 section 2.1, taken over from RFC-0297); a cell that replaces its content
   frees the new content normally and never frees a static block. *(Replaces the first draft's `Heap` placement and
   its dependency on RFC-0143.)*
5. **`Sync`.** `T` must be `Sync` (RFC-0003), so fibers share it without data races, as Rust requires of `static`.
6. **No `static var`.** A `static` changes only through a cell in it: RFC-0281's `Mutex` and `TokenCell`, and atomics.
   Its borrows and guards are ordinary local borrows, so the borrow checker needs no rule across calls (the problem of
   Rust's `static mut`, which needs `unsafe`, and which Metel does not have).
7. **Out of reach of compile-time code.** Reading or writing a `static` from compile-time code is a stage error naming
   the chain (RFC-0293), since its content changes at run time: `let A := HITS.fetch_add(1)` is rejected, and the
   order of compile-time evaluation stays unobservable (RFC-0294 section 4).
8. **Run-time values computed once** are a `static` of a synchronized lazy type, filled on first use. This needs a
   `Sync` form of RFC-0199's `Lazy` (its open questions 1 and 2), like Rust's `LazyLock`; a type of std, not a lang item.
9. **No destructor at program exit.** A `static`'s value lasts until the process ends, as in Rust; C++'s destructors
   at exit bring an order of destruction this design avoids.

---

## Alternatives considered

- **Bare `static var` (Rust's `static mut`).** Needs `unsafe`, which Metel does not have, and breaks borrow checking
  across calls (RFC-0297, Motivation 3).
- **Swift's run-time exclusivity checks on globals.** A check and a trap on every access, for what cells express.
- **Run-time initializers, eager or lazy (the first draft).** Eager needs an order across modules, which RFC-0294's
  cycles do not have; lazy is what `Lazy` in a `static` gives, as a library type.
- **Placement in `Heap` (the first draft).** Ties `static` to RFC-0143; static data needs no allocator.
- **`RcToken` brands for mutation (the first draft).** One of RFC-0281's cells (`TokenCell`); RFC-0281 owns the choice.

---

## Interactions

- **RFC-0297.** Module-level constants, the static blocks of allocated values, and the error for a module-level `var`,
  which points here.
- **RFC-0294.** Initializers computed at compile time, so no initialization order across cycles.
- **RFC-0281.** The cells a `static` holds; `Sync` for those shared across fibers.
- **RFC-0199.** `Lazy<T>`; a `Sync` form is needed for run-time values computed once.
- **RFC-0003.** `Sync`.
- **RFC-0076, RFC-0291.** Brands, needed by `TokenCell`.

---

## Open questions

1. **Thread-local or per-fiber storage.** Different semantics (one instance per fiber); a separate RFC if wanted.
2. **Which cells std provides first**, and whether atomics are part of RFC-0281 or their own RFC.

---

## Decision

**Outcome:** *(pending)*
**Target:** *(set when accepted — after RFC-0297, RFC-0281 and a `Sync` form of RFC-0199)*
