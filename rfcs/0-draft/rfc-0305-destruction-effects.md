---
id: rfc-0305
title: "Destruction Effects"
date: '2026-12-23'
status: draft
bucket: core
---

> **Opened 2026-12-23 (language owner).** RFC-0245 rows describe explicit calls only until each type has a checked
> destruction-effect summary (its section 10 and open question 8, metel-core#1674). Several RFCs rest on that summary:
> RFC-0290's lends (a callee's local destructor may write the lent cell), RFC-0300's observability, RFC-0139's
> collection, and RFC-0245's own restricted contexts. The language owner chose to specify it as its own RFC, integrated
> into the spec **before** the RFCs that rely on it. It needs RFC-0245's rows; it is integrated with them, or right after.

## Summary

Every type has a **destruction row**: the row that dropping a value of the type may perform. It is decided by the type,
in the same clauses and order as what a drop uses for the borrow checker (`spec.ownership.borrow-checking.liveness.legality-2`).
A body's row includes the destruction rows of every value it drops, implicit drops included, so a row describes
everything a call may do. A type parameter's destruction row is a row parameter of the function, joined into its row
where its body may drop one, as RFC-0245 rule 4b joins a callback's row. A bound `T: drops .{ ..E }` limits it.

## Motivation

```metel
struct Guard<'d> { c: &Cell<'d, String> }
extend<'d> Guard<'d>: Deinit { fun deinit(self) effects .{ Mutate<'d> } { self.c.set("reset"); } }

fun helper(c: &Cell<'d, String>) {        // today's row: no explicit write
    let g := Guard(c = c);
}                                         // g's deinit writes 'd here

c.with(|s| { helper(&c); s.len() })       // the lend sees helper's row, which shows no write; s now points at a freed String
```

Under this RFC `g`'s drop performs `Mutate<'d>`, so `helper` must state it (RFC-0245 rule 4a: an operation entry is
written, never inferred), and the lend rejects the call. The same gap lets a
string placeholder's temporary perform I/O in its destructor (#1674), a value dropped inside a refinement predicate
change state, and a `GcHeap` collection run a destructor with effects (RFC-0139 section 6).

## Proposal

### 1. The destruction row of a type

`drops(T)` is decided where the drop is checked, in a generic body before instantiation. The first clause that applies
decides:

1. **A storage type of the standard library** (`Box<T>`, `List<T>`'s buffer, and the others its RFC declares): the
   destruction row of its elements, trusted as its drop use is (`liveness.legality-4`).
2. **A type that may have a `deinit`:** the `deinit`'s row, joined with the destruction rows of the fields still
   initialized when its body ends. A `deinit` states its row as any function of its visibility does (RFC-0245 rules 4
   and 4a); the row of the `Deinit` implementation is part of the type's interface.
3. **A struct, tuple, record, array or enum without one:** the union of its fields', elements' or variants'.
4. **A closure whose environment is known:** the union of its owned captures'.
5. **A type with no drop glue:** `.{}`.
6. **A type parameter:** its own destruction row, `..drops(T)` (section 3).
7. **A type whose destruction is otherwise not known** (an aspect object or existential without a `drops` clause, a
   function type, an opaque or native type): its declared row, if it has one (section 4), and otherwise unknown. An
   unknown row satisfies no negative entry and fits no written row.

### 2. A body's row includes its drops

Every drop a body performs contributes the destruction row of its type at that point:

- a binding or temporary whose scope ends, on every path, unwinding included;
- the old value of an assignment and of a cell's `set` or `replace`;
- a discarded result;
- the frames of an abandoned continuation (RFC-0140 section 5).

A written row must fit them (RFC-0245 rule 1). A function with no written row covers the markers they perform (rule 4),
but an operation entry is never implied (rule 4a), so `helper` above must write `effects .{ Mutate<'d> }`; without it,
or with `effects .{}`, the error names `g`'s drop.

### 3. Type parameters

A type parameter `T` of a function whose body may drop a `T` gives the function the row parameter `..drops(T)`, joined
into its row as RFC-0245 rule 4b joins a callback's row:

```metel
fun discard<T>(x: T) { }
// is fun discard<T>(x: T) effects .{ ..drops(T) }
discard(5);                  // drops(i64) = .{}: the call performs nothing
discard(Guard(c = &c));      // the call performs Mutate<'d>
```

A written row does not need to list it: a generic function passes on its arguments' destruction as it passes on its
callbacks' operations (Swift's `rethrows`). Where the destruction must be limited, a bound says so:

```metel
fun quiet<T>(x: T) effects .{} where T: drops .{} { }      // only types whose drop performs nothing
```

### 4. Aspect objects and natives

- **An aspect object** carries a `drops` clause in its type, `Dyn<A + drops .{}>` or `Box<dyn fun() + drops .{ ..E }>`.
  Coercing a value to it checks its destruction row against the clause. Without one, its destruction row is unknown.
- **A native or opaque host type** declares the row of its host destructor, trusted as a native's row is (RFC-0245
  section 9). Without one, it is unknown.

### 5. What relies on it

| RFC | Use |
|---|---|
| RFC-0245 | Restricted contexts: rows describe every call, so section 10's "explicit calls only" is removed |
| RFC-0290 | A lend's exclusion counts a call's full row, callee drops included (section 3, rules 1 and 3) |
| RFC-0300 | A computation that lacks `.Shared` observes no change; an unknown destruction row counts as observable |
| RFC-0139 | `collect` runs only destructors whose rows are `.{}` |
| #1674 | Restricted interpolation: a placeholder's temporaries are dropped with their rows |

### 6. Order

This RFC is integrated into the spec with RFC-0245's rows or right after them, and before RFC-0290, RFC-0300 and
RFC-0139, each of which states its dependency. Until it is integrated, those RFCs keep their interim rule: a
destruction that is not known counts as both a read and a write of every domain.

## Prior art

- **Rust.** `Drop` may do anything and is not tracked; in a `const fn`, `T: ~const Destruct` bounds what dropping a `T`
  may do. Section 3's `T: drops .{}` is the same bound for every effect.
- **C++.** Destructors are `noexcept` by default: one fact about destruction, declared by the type.
- **Koka.** Reference counting is implicit and not an effect; destruction has no user code to track.
- **Swift `rethrows`.** A function that throws only what its arguments throw; section 3 does the same for destruction.
- **The drop check (RFC-0122, integrated).** What a drop uses is decided by type, in the same clauses as section 1.

## Interactions

- **RFC-0245.** Rows, rules 4 to 4b, natives' trusted rows (section 9); section 10 and open question 8 are answered here.
- **RFC-0122.** Section 1 follows `liveness.legality-2` clause for clause.
- **RFC-0290, RFC-0300, RFC-0139.** Rely on it (section 5).
- **RFC-0089, RFC-0194.** A linear value's failure ending is a drop and contributes its row.
- **RFC-0140.** An abandoned continuation's unwinding contributes its frames' drops.
- **RFC-0274.** Aspect objects and existentials carry the `drops` clause of section 4.

## Open questions

1. **Spelling.** `T: drops .{ ..E }`, `drops(T)` in a row, and `+ drops ..` on an aspect object are candidates.
2. **Aspect objects without a clause.** Unknown (section 4), or `.{}` by default with a clause to widen? Unknown is sound
   and costs every `Box<dyn ..>` dropped in a restricted context; `.{}` by default needs a check at every coercion.
3. **Unwinding paths.** Every drop on an unwinding path counts (section 2). Is a separate row for paths that only run on
   panic useful, so that a destructor that logs on panic does not mark every caller?
4. **`deinit` rows of private types.** Inferred from the body, as any non-`pub` function's (RFC-0245 rule 4), or always
   written, since the row is part of the type's interface?

## Decision

**Outcome:** *(pending)*
