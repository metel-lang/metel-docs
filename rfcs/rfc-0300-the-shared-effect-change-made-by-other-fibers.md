---
id: rfc-0300
title: "The Shared Effect: Change Made by Other Fibers"
date: '2026-12-20'
status: draft
bucket: core
---

> **Acceptance with RFC-0290 in v0.19.0 (language owner, 2026-12-21).**

> **Draft (2026-12-20).** Raised by the comparison of RFC-0290 with Rust in programs with several fibers: RFC-0290
> promises that `&T` does not change in code whose row lacks the domain's effect, and `Mutex` and atomics break that
> promise without any effect. RFC-0290 section 5 says sharing across fibers "is a different effect"; this RFC proposes
> it. It belongs to option A of metel-core#2518 (RFC-0290 section 7). All syntax is illustrative. Nothing here is
> accepted or implemented.
>
> **Adversarial review (2026-12-20).** Writes perform `.Shared` too (alternative 5, adopted), the drop of an `Arc` that
> may be the last does when the value's destruction can be observed, libraries assert their rows with `unsafe effects`
> (RFC-0245 section 5), and a private domain is `Send` only when its state is (section 6).

## Summary

`Shared` is a marker effect (RFC-0245). An operation performs it when it reads or writes state that another fiber can
reach at the same time, or when its result can depend on what another fiber does: locking a `Mutex`, loading or storing
an atomic, sending or receiving on a channel, reading a count that another fiber can change. A computation whose row
lacks `.Shared`, `.Private`, and `Write<'d>` for every domain it can reach (RFC-0290), sees no change made by anyone
else while it runs. Reference counts are the one exception to what it may leave behind: it may clone or drop an
`Arc`, and only code that performs `.Shared` can observe the count (section 3).

```metel
effect Shared;                                       // a marker, declared in std

fun stable(a: &Atomic<i64>) -> bool effects .{} {
    a.load(SeqCst) == a.load(SeqCst)                 // error: load performs .Shared
}

fun sample(a: &Atomic<i64>) -> i64 effects .{ .Shared } { a.load(SeqCst) }

fun total(m: &Mutex<List<i64>>) -> i64 effects .{ .Shared } {
    with items := with_lock(m);                      // RFC-0291; lock performs .Shared
    items.iter().sum()
}

fun drain(m: Mutex<List<i64>>) -> List<i64> effects .{} { m.into_inner() }   // owned: no other fiber can reach it
```

The `Send` and `Sync` markers of RFC-0003 stay as they are: `Sync` says that a type may be reached from several fibers
at once, and `Shared` says that a computation observes what the other fibers do.

---

## Motivation

RFC-0290 section 4 makes `&T` a promise again: in a computation whose row lacks `Write<'d>` for every domain it can
reach, two reads through `&T` give the same result, a checked refinement (RFC-0202) still holds, an opened existential
(RFC-0274) keeps its type. Domains are fiber-local, so their cells never change behind another fiber's back (RFC-0290
section 5).

Sharing between fibers is left to RFC-0003, which uses Rust's tools: `Arc`, `Mutex`, `RwLock`, `Atomic`, channels. Each of
them changes behind a shared reference with nothing in the row:

```metel
struct Job { state: Arc<Atomic<i64>> }

type Running := Job satisfying (self.state.load(SeqCst) == RUNNING);   // checked once, at construction (RFC-0202)
```

RFC-0202 checks the predicate once and then lets the type stand for it. Here another fiber can store a new state the next
moment, and a `Running` no longer is. So RFC-0290's promise holds for
domain cells and not for state shared between fibers, and every place that relies on it (refinements, proofs about named
values in RFC-0279, comptime sharing in RFC-0132) has to know which of the two it is looking at. Rust has the same split
and handles it with an internal marker, `Freeze`, which RFC-0281 would bring back as `Frozen`. RFC-0290 removed the need
for that marker for cells; this RFC removes it for state shared between fibers, with the mechanism RFC-0290 already uses.

---

## Proposal

### 1. The marker

```metel
effect Shared;
```

`Shared` is a marker (RFC-0245 section 1): a label, written `.Shared` in a row, with no handler and no operations. No
handler can remove it by wrapping, and no type can implement it. It is not indexed by a brand: state shared between fibers
can be reached through any `Arc`, cloned and passed anywhere, so there is nothing for a brand to name (alternative 4).

### 2. What performs it

An operation performs `.Shared` when **it reads or writes state that another fiber can reach at the same time, or its
result, or whether it returns, can depend on what another fiber does**. In std:

| Type | Operations that perform `.Shared` |
|---|---|
| `Mutex<T>` | `lock`, `with_lock`, `try_lock` |
| `RwLock<T>` | `read`, `write`, and their `try_` forms |
| `Atomic<T>` | `load`, `store`, `swap`, `compare_exchange`, every `fetch_` operation |
| `Chan<T>` and its views | `send`, `recv`, `try_recv`, `close`, `select` (RFC-0003) |
| `Arc<T>`, and `Weak<T>` if RFC-0074 adds it | `strong_count`, `weak_count`, `get_mut`, `try_unwrap`, `upgrade`; dropping an `Arc` that may be the last, when `T`'s destruction can be observed |
| a `OnceLock<T>`, or a `Lazy<T>` reached from several fibers (illustrative) | `get`, `get_or_init` |
| `Fiber<T>` | `is_finished`, and `join` (open question 4) |

Some operations on the same types do not perform it:

- **Count upkeep:** `Arc::clone`, and dropping an `Arc` whose `T` has an empty destruction summary and the no-panic
  guarantee (RFC-0245 sections 8 and 10). The count is state that other fibers reach, but nothing observes it except
  the operations of the table, which perform `.Shared`; and when destroying `T` can do nothing visible, it does not
  matter which fiber's drop is the last. Otherwise the drop performs `.Shared`: whether it runs `T`'s destructor, and so
  whether it can panic or do what that destructor does, depends on whether another fiber dropped its clone first. A
  destruction summary that is not known counts as observable (metel-core#1674; RFC-0305, which is integrated before this RFC).
- **Exclusive access:** `Mutex::get_mut(&var self)`, `Mutex::into_inner(self)`, `Atomic::get_mut`,
  `Atomic::into_inner`. A `&var` or an owned value cannot be reached by another fiber, as `&var Cell<'d, T>` gives
  `&var T` with no effect (RFC-0290 section 2).

Locks that are written as libraries perform `.Shared` by declaring it. Their bodies use `unsafe` (RFC-0026), which has
the top row of markers (RFC-0245 section 5), so they assert their row with `unsafe effects .{ .Shared }`: the row is
taken as declared and the body is not checked against it. The assertion is an obligation the compiler does not check: a
lock that leaves `.Shared` out of its row breaks the promise of section 3. The std natives get the row in RFC-0245's
native audit.

### 3. What a row without it promises

RFC-0290 section 4's table gains a column for state shared between fibers:

| A computation whose row | Reads through `&T` of domain cells | Reads of state shared between fibers |
|---|---|---|
| lacks `Write<'d>` for every reachable `'d`, `.Private` and `.Shared` | equal | equal; no operation that could see a change exists, and none that changes shared state other than a reference count |
| has `Write<'d>` | may differ in cells of `'d` | as the `.Shared` column says |
| has `.Shared` | as the `Write<'d>` column says | may differ: another fiber may change the state between two operations |

A refinement predicate, a proof about a named value or a value shared at comptime asks for a row without `.Shared`, as it
already asks for one without `Write<'d>` and `.Private` (RFC-0290 section 6a). Since writes perform `.Shared` as well, a
predicate that stores to an atomic is rejected too: it would change shared input while it is checked. The promise is
about what code sees: count upkeep (section 2) may happen in a row without `.Shared`, since the count is observed only
by operations that perform it, and the same holds for the reservation a dropped `View` releases (RFC-0290 section 6a,
rule 4). No marker on types is needed: a type that contains a `Mutex` is not special;
the operations that read through it are.

### 4. Rows that are not written

A named function with no `effects` clause is unrestricted for markers (RFC-0245 rule 4), so it may perform `.Shared`
without saying so. A private function's row is inferred, and a `pub` function's is not. So `.Shared` is written where a
row is written, and costs nothing elsewhere. The places that rely on section 3 already require a declared row (a
refinement predicate, RFC-0202; a function used at comptime, RFC-0132), so the promise is available exactly where it is
asked for.

### 5. It is never discharged

A marker has no handler. A function that spawns fibers, lets them communicate and joins them keeps `.Shared` in its row:
the order in which they communicated is not fixed, and the result may show it. Deterministic parallelism, where a
computation over several fibers is shown to give one result, is a separate question (open question 6).

### 6. Domains and private domains

Domain cells (RFC-0290) are fiber-local, and their operations are `Read<'d>` and `Write<'d>`, never `.Shared`. A
`Private<S>` (RFC-0290 section 6a) is never `Sync`, since its flag is not atomic, and is `Send` only when its state is:
an `Rc` packed inside whose clone stayed behind would otherwise change one count from two fibers. Entering it performs
`.Private`, not `.Shared`, since only one fiber reaches it. A view taken through the lock's guard is anchored to the
guard, so the lock is not released while the view is live, and the guard's release is a write that `with_lock`
already performs under `.Shared` (RFC-0290 section 6a, "Behind a lock"). A `Mutex<Private<S>>` is how one object's private state is shared between fibers:
locking performs `.Shared`, and entering inside the lock does not.

### 7. Under RFC-0281

If metel-core#2518 chooses untracked cells (RFC-0290 section 7, option B), `&T` already may change behind a `Cell`, and
`.Shared` would add a guarantee only for code that also has no cell in reach, which needs RFC-0281's `Frozen` marker
anyway. This RFC is then not needed. It is part of option A.

### 8. In Metel-Core

A marker has no run-time form. In the formal model (RFC-0241), `.Shared` marks the operations whose semantics read the
shared heap that other threads of the concurrent semantics also write; a computation without it is a function of its
inputs and of the fiber-local heap, which is what section 3 states.

---

## Prior art

| System | State shared between threads | How code that observes it is marked |
|---|---|---|
| **Rust** | `Mutex`, `RwLock`, atomics, channels | not marked; the internal `Freeze` trait says which types contain interior mutability |
| **Haskell** | `MVar`, `IORef` with atomics, `TVar` | in `IO`, or in `STM` for transactions: the monad marks it, with no finer split |
| **Koka** | no shared-memory concurrency in the language | the `st<h>` effect for local state; the model RFC-0290 follows |
| **Pony** | actors; reference capabilities `iso`, `val`, `tag` | the type: a `val` is deeply immutable and can be shared, a `tag` cannot be read |
| **Swift** | actors, `Sendable`, `Mutex` and atomics in the Synchronization library | access to another actor's state is `await`ed; locks and atomics are not marked |
| **OCaml 5** | `Atomic`, `Mutex`, domains | not marked |

`Shared` is closest to Haskell's `IO` for this purpose, narrowed to the one fact that section 3 needs.

## Interactions

- **RFC-0290.** Section 4's promise covers state shared between fibers as well (section 3). Section 5's "a different
  effect" is this one.
- **RFC-0003.** `Mutex`, `RwLock`, `Atomic` and channel operations perform `.Shared` (section 2). `Send` and `Sync` are
  unchanged.
- **RFC-0245.** A marker under rule 4 (section 4); its natives get the row in the native audit; never discharged
  (section 5); libraries assert their rows with `unsafe effects` (section 5 there).
- **RFC-0074.** `Arc` counts that another fiber can change perform `.Shared`; cloning does not, nor dropping when the
  value's destruction cannot be observed.
- **RFC-0202, RFC-0279, RFC-0132.** What section 3 gives back.
- **RFC-0281.** Not needed under its model (section 7).
- **RFC-0026.** Libraries that build locks on `unsafe` declare `.Shared` as an unchecked obligation.
- **RFC-0241.** Section 8.

## Alternatives considered

1. **A marker on types,** `Frozen` (RFC-0281), narrowed to types that contain a lock or an atomic. It is the marker
   RFC-0290 set out to avoid, and it says which values can change rather than which code can see a change.
2. **An entry that is never implied,** as an operation entry is (RFC-0245 rule 4a), so that every function that locks
   says so even without a row. Stronger, and every `pub` function that touches a `Mutex` would need a clause, which is
   more than the places that use section 3 ask for. It can be adopted later without breaking programs that declare
   rows.
3. **Part of an `IO` marker.** One label for all interaction with the outside world. A refinement predicate that may not
   do I/O but may read an atomic would have no row to ask for, and the other way round.
4. **One entry per shared value,** `Shared<'s>` with a brand on each `Arc`. Finer, but a brand on every `Arc` type, and
   rows that name each one; nothing in section 3 needs the precision.
5. **Writes do not perform it,** as the first draft had it: only operations whose result depends on another fiber.
   `store` observes nothing, but a refinement predicate with no `.Shared` could then store to an atomic and change shared
   input while it was being checked. Set aside in the adversarial review of 2026-12-20; count upkeep is the one write that
   stays exempt (section 2), because nothing reads a count without `.Shared`.
6. **Nothing,** as in Rust. RFC-0290's promise would then hold only for programs with one fiber, and the places that rely
   on it would need `Frozen` to tell the cases apart.

## Open questions

1. **The name.** `Shared` repeats the word that `&T` uses for a shared reference; `Concurrent` or `Observe` are
   possible. `Sync` is taken by the aspect.
2. **Blocking.** `lock` and `recv` can wait for ever. Is waiting `.Diverge` (RFC-0245 section 7), or is it the
   concurrency design's to say?
3. **Channels.** Are channel operations `.Shared`, or a marker of their own (`.Communicate`), since a program that only
   passes ownership through channels has no shared memory to observe?
4. **`join`.** A joined fiber's result can depend on the order in which fibers ran. Does `Fiber<T>` carry its body's row,
   so that `join` performs that row as a call would, or does `join` perform `.Shared`?
5. **Counts within one fiber.** `Rc::strong_count` (RFC-0074) can change between two reads in code with no effect, when a
   callee clones the `Rc`. That is not between fibers, so it is not this marker's; it is the same promise. Does
   `strong_count` take `&var`, or a domain's `Read`?
6. **Deterministic parallelism.** Can a computation over several fibers be shown to give one result (fork and join over
   disjoint data, scoped fibers in RFC-0003), so that it lacks `.Shared` though it spawns?

## Decision

**Outcome:** *(pending)*
