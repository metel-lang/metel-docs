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
everything a call may do. A type parameter's destruction row is a row parameter of the function, joined into an
unwritten row where its body may drop one, as RFC-0245 rule 4b joins a callback's row, and listed in a written row. A
bound `T: drops .{ E }` limits it. An erased type's destruction row is markers only unless its `drops` clause says
more, so no destruction row is unknown.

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
change state, and a `GcHeap` collection run a destructor with effects (RFC-0139 section 5).

## Proposal

### 1. The destruction row of a type

`drops(T)` is decided where the drop is checked, in a generic body before instantiation. The first clause that applies
decides:

1. **A storage type of the standard library:** the destruction row of its elements joined with the **release row** of
   the storage itself, both declared by the RFC that owns the type, as its drop use is (`liveness.legality-4`). The
   release row is what releasing the storage may perform besides the elements' drops: `.{}` for a global-heap `Box<T>`
   (RFC-0289) and `List<T>`'s buffer (RFC-0124) and for `Rc<T>`. For `Arc<T>` (RFC-0074) it is `.{ .Shared }` when
   `T`'s destruction can be observed, since whether a handle is the last depends on another fiber, and `.{}` when
   `drops(T)` is `.{}` and `T`'s drop cannot panic (RFC-0300 section 2), so `fun release(x: Arc<i64>) effects .{} {}`
   is accepted. The drop-use fact alone does not give a release row. **A storage type whose RFC declares none is not
   covered by this clause:** the next clause decides, by its `deinit`, whose written row lists what it drops
   (`..drops(T)`) and what its allocator's release performs. So `Box<Guard<'d>, ArenaRef<'a>>`, which has no fact until
   RFC-0143 states one, performs `Mutate<'d>` when dropped, and `fun release(x: Box<Guard<'d>, ArenaRef<'a>>) {}`
   must write it. Clause 7's markers-only default is for erased types only, where a pack checks it. RFC-0143 section
   6.4 (proposed 2026-12-24) would replace the per-type release rows with one. A storage primitive's release row is its
   free capability's `Dealloc::dealloc` row joined with its own destruction row (`A::Effects` under open question 1's direction). RFC-0074 section 2a adds `.Shared` for atomic
   counts when the payload's destruction or the release can be observed. So `Arc`'s row is `.{}` only when both are
   `.{}` and neither can panic. The std storage types are structs over the primitives, decided by clause 3, whose
   per-variant enum rule is unchanged. RFC-0143 section 6.5 (under discussion) also proposes narrowing clause 2 for a
   `deinit` with a narrowed receiver, and a std `Quiet` alias under open question 1's direction.
2. **A type that may have a `deinit`:** the `deinit`'s row, joined with the destruction rows of the fields still
   initialized when its body ends. A `deinit` states its row as any function of its visibility does (RFC-0245 rules 4
   and 4a); the row of the `Deinit` implementation is part of the type's interface.
3. **A struct, tuple, record, array or enum without one:** the union of its fields', elements' or variants'.
4. **A closure whose environment is known:** the union of its owned captures'.
5. **A type with no drop glue:** `.{}`.
6. **A type parameter:** its own destruction row, `..drops(T)` (section 3).
7. **An erased type** (an aspect object or existential, a written function type, an opaque type): its `drops` clause,
   and without one the **markers-only** row: its drop may perform markers, which an unwritten row covers (RFC-0245 rule
   4), and no operation, which none may imply (rule 4a). The clause, or the default, is checked where a value is packed
   into the type (section 4), so `fun release(x: Box<Dyn<A>>) {}` performs at most markers when `x` is dropped and
   needs no written row. A native or host type declares its row (section 4). So no destruction row is unknown.

### 2. A body's row includes its drops

Every drop a body performs contributes the destruction row of its type at that point:

- a binding or temporary whose scope ends, on every path, unwinding included;
- the old value of an assignment and of a cell's `set` (`replace` returns the old value, which is dropped where its new
  owner drops it, RFC-0290 section 2);
- a discarded result;
- the frames of an abandoned continuation (RFC-0140 section 5).

A written row must fit them (RFC-0245 rule 1). A function with no written row covers the markers they perform (rule 4),
but an operation entry is never implied (rule 4a), so `helper` above must write `effects .{ Mutate<'d> }`; without it,
or with `effects .{}`, the error names `g`'s drop.

Drops count for control as well as for the row. A destructor that may panic makes the body that drops its value not
control-transparent (RFC-0245 rule 8), whatever its row, so under RFC-0245 section 8's ambient panic a no-panic
guarantee is carried through implicit drops too.

### 3. Type parameters

A type parameter `T` of a function whose body may drop a `T` gives a function **with no written row** the row
parameter `..drops(T)`, joined into its row as RFC-0245 rule 4b joins a callback's row:

```metel
fun discard<T: Discard>(x: T) { }
// is fun discard<T: Discard>(x: T) effects .{ ..drops(T) }
discard(5);                  // drops(i64) = .{}: the call performs nothing
discard(Guard(c = &c));      // the call performs Mutate<'d>
```

A generic function passes on its arguments' destruction as it passes on its callbacks' operations (Swift's
`rethrows`). **A written row is exact about it**, as about any entry, so nothing widens it unseen: it lists
`..drops(T)`, or a bound limits `T`:

```metel
fun pass_on<T: Discard>(x: T) effects .{ ..drops(T) } { }      // passes it on, written
fun quiet<T: Discard>(x: T) effects .{} where T: drops .{} { } // only types whose drop performs nothing
fun wrong<T: Discard>(x: T) effects .{} { }                    // error: dropping `x` performs ..drops(T)
```

### 4. Aspect objects and natives

- **An erased type** carries a `drops` clause in its type, a form this RFC adds: `Dyn<A + drops .{ E }>`, and for a
  written function type, which is `Dyn<Call<..>>` behind a pointer (RFC-0274 sections 8 and 9), `Box<Dyn<Call<(), ()> +
  drops .{ E }>>`. Packing a value into it checks the value's destruction row against the clause, or against the
  markers-only default when there is none (section 1, clause 7). Packing a `Guard<'d>` into a `Box<Dyn<A>>` is an error
  that names its `Mutate<'d>` and the clause to write.
- **A native or opaque host type** declares the row of its host destructor, trusted as a native's row is (RFC-0245
  section 9). A native type that declares none is an error at its declaration.

### 5. What relies on it

| RFC | Use |
|---|---|
| RFC-0245 | Restricted contexts: rows describe every call, so section 10's "explicit calls only" is removed |
| RFC-0290 | A lend's exclusion counts a call's full row, callee drops included (section 3, rules 1 and 3) |
| RFC-0300 | A computation that lacks `.Shared` observes no change; dropping an `Arc` performs `.Shared` (section 1, clause 1) |
| RFC-0139 | `collect` runs only destructors whose rows are `.{}` (its section 5) |
| #1674 | Restricted interpolation: a placeholder's temporaries are dropped with their rows |

### 6. Order

This RFC is integrated into the spec with RFC-0245's rows or right after them, and before RFC-0290, RFC-0300 and
RFC-0139, each of which states the dependency. The spec therefore never needs an interim rule for them. Today none of
the four is integrated, so neither a lend nor `collect` relies on this checker yet. Each draft's own interim reading:

- **RFC-0290** has none: it relies on this RFC (section 3, Destructors).
- **RFC-0300** counts a destruction whose row it cannot see as observable.
- **RFC-0139** admits a collected type only under its section 5 (no `deinit` on a type that mentions `'g`).

## Prior art

- **Rust.** `Drop` may do anything and is not tracked; in a `const fn`, `T: ~const Destruct` bounds what dropping a `T`
  may do. Section 3's `T: drops .{}` is the same bound for every effect.
- **C++.** Destructors are `noexcept` by default: one fact about destruction, declared by the type.
- **Koka.** Reference counting is implicit and not an effect; destruction has no user code to track.
- **Swift `rethrows`.** A function that throws only what its arguments throw; section 3 does the same for destruction.
- **The drop check (RFC-0122, integrated).** What a drop uses is decided by type, in the same clauses as section 1.

## Interactions

- **RFC-0303 (integrated 2026-12-25).** A conversion between a quantified callable and its instances keeps the value's
  destruction effects, and a packing checks them as any packing does (RFC-0303 section 6). The spec has no destruction
  effects yet, so `spec.functions.callable-types.legality-18` states only that environment loans are kept; integrating
  this RFC adds the destruction effects to that rule.
- **RFC-0245.** Rows, rules 4 to 4b, natives' trusted rows (section 9); section 10 and open question 8 are answered here.
- **RFC-0122.** Section 1 follows `liveness.legality-2` clause for clause.
- **RFC-0290, RFC-0300, RFC-0139.** Rely on it (section 5).
- **RFC-0089, RFC-0194.** A linear value's failure ending is a drop and contributes its row.
- **RFC-0140.** An abandoned continuation's unwinding contributes its frames' drops.
- **RFC-0274.** Aspect objects and existentials carry the `drops` clause of section 4.

## Open questions

1. **Spelling.** `T: drops .{ E }`, `drops(T)` in a row, and `+ drops ..` on an aspect object are candidates.
   **Under discussion (language owner, 2026-12-24): no `drops` keyword.** One invented word in four roles (an operator,
   a splice, a bound and an aspect-object clause) reads badly, and a third drop aspect beside `Deinit` and `Discard` is
   not wanted. The direction under discussion puts the row on the existing lang item, as an associated row:
   `@lang::discard aspect Discard { row Effects; }`. The compiler computes it by section 1's clauses, as it computes
   `Discard` today (`spec.ownership.ownership-classes.legality-1`). `Deinit` stays the hook, whose method row feeds clause 2.
   - **Forms**, each an existing construct:
     - in a row, `effects .{ .Log, T::Effects }`;
     - "performs nothing", `T: Discard<Effects = ..{}>`;
     - "passed on", `T: Discard<Effects = E>` with a row binder `E`;
     - an aspect object, `Dyn<Show + Discard<Effects = E>>`, with the markers-only default when unbound.
   - **Needs:**
     - associated rows (now RFC-0317, 2026-12-30): an aspect member that is a row, used bare like an RFC-0208 binder, with RFC-0082's
       projection and binding rules;
     - `Copy` entailing `Discard<Effects = ..{}>`;
     - projection on a concrete type;
     - aspect objects with a binding (RFC-0274);
     - aspect aliases with bindings for a std `Quiet` (RFC-0039).
   - **Spelling drift found on the way.** RFC-0208 as implemented uses a row binder bare (`.{ .id: i32, R }`), and `..R`
     applied to a row is an error (`spec.types.generics.row-binders.legality-5`). `..` extracts a row from a type
     (`row-extraction.legality-1`). This RFC's binder uses are respelled bare (`T: drops .{ E }`, 2026-12-24, with
     RFC-0245 open question 3(c)). `..drops(T)` keeps its spelling until this question is decided, although it is also
     extraction applied to a row.
2. ~~**Aspect objects without a clause.**~~ Answered 2026-12-23 (pre-merge review): the markers-only row by default,
   checked at every pack (section 1, clause 7). An unknown row could not be represented in a function with no written
   row, since an operation is never implied.
3. **Unwinding paths.** Every drop on an unwinding path counts (section 2). Is a separate row for paths that only run on
   panic useful, so that a destructor that logs on panic does not mark every caller?
4. **`deinit` rows of private types.** Inferred from the body, as any non-`pub` function's (RFC-0245 rule 4), or always
   written, since the row is part of the type's interface?
5. **"At most" for destruction (investigated 2026-12-24).** A closed bound on a row is exact (`spec.types.generics.row-bounds`),
   and RFC-0245 keeps "at most" for `effects` clauses on callables only. Every use this RFC and RFC-0290 make fits:

   | Use | Form |
   |---|---|
   | dropping performs nothing (section 3's `quiet`) | an exact binding to the empty row: its only subset is itself |
   | dropping performs whatever, and the caller is told (`T: drops .{ E }`) | a binding to a row binder, which the function's row names |
   | dropping does not write `'d` (RFC-0290's lends) | an absence bound on that binder, `E: !{ Write<'d> }`, which reads the expanded row as a lend needs |
   | an aspect object with a clause (section 1, clause 7) | the object's row is exactly the clause; packing a value whose row is a subset is subsumption, as for callables |

   **The gap:** a generic `T` whose drop performs at most a non-empty closed row has no form, and no draft needs it.
   - **Workarounds:** pass the row on with absence bounds, or let a written row include destruction implicitly
     (open question 7).
   - **If a use appears:** the general fix is optional entries in a closed bound, `.{ .Log? }`, which would serve
     records too. It is not proposed without a use case.
6. **"Cannot panic" depends on RFC-0245 section 8.** "Quiet" also means that the drop cannot panic: section 3's `quiet`,
   `Arc`'s `.{}` row, and the release row of RFC-0143 section 6.4 (proposed in metel-docs#951) all rely on it.
   - **Under position B** (`.Panic` tracked), an empty destruction row implies it, and nothing more is needed.
   - **Under position A** (ambient, the working position), an empty row says nothing about panicking. "Quiet" then
     needs a second construct:
     - a positive marker, section 8's candidate 1, which would have to apply to a type's destruction and not only to
       a callable;
     - or `!.Panic`, which, being a negative entry, needs an open bound and so cannot be combined with the exact empty
       binding.
   This is an argument for section 8 to weigh, not a decision here. Until it is decided, this RFC states no-panic in
   prose (RFC-0300 section 2).
7. ~~**Whether a written row lists destruction.**~~ Decided 2026-12-24 (language owner): **a written row is complete**,
   as section 3 says. A function that drops a `T` and writes a row lists `T`'s destruction, or bounds `T`. Only an
   unwritten row joins destruction implicitly (section 3, as RFC-0245 rule 4b joins a callback's row).
   - **Why.** Call sites behave the same under either rule, since an implicit join would be made at each call from the
     argument's type. The difference is what a signature says. With complete rows, no destruction is implied: what
     dropping the inputs performs is in the written row, or bounded. The row a call performs is the signature's
     elaborated row, which still joins what RFC-0245 already joins: an elided callback's row by rule 4b, as in
     `fun invoke(f: fun()) effects .{} { f(); }`, and ambient panic while RFC-0245 section 8 keeps position A. So
     `effects .{}` means "performs nothing" only once those are bounded too (`f: fun() effects .{}`). This is Koka's design: written rows
     are complete, unannotated code is inferred, and polymorphism comes from row variables (here `T::Effects`).
   - **Rejected: the implicit join** of the inputs' destruction into written rows. It writes less, but a written
     `effects .{}` on generic code would mean "nothing beyond dropping its inputs", and the strongest promise would need
     a further keyword.
   - **So no `pure` or `total` keyword is needed** for "performs nothing at all": `effects .{}` with bounded callbacks
     says it, and a bound such as `T: Quiet` makes it hold for every `T`. Under position A, "and cannot panic" needs
     open question 6's answer.
   - **An elided allocator in a written row** follows the result-elision rule of RFC-0143 section 9.4, rule 3: the
     receiver's allocator in a method; otherwise the inputs' allocator when they all have the same one, the global heap
     when none has one, and an error asking for `A` otherwise. An `effects` clause is an output of the signature, as the result is.
   - **The short projection.** A projection on a concrete type may be written unqualified, `Box<Guard<'d>>::Effects`,
     when no other aspect of the type declares `Effects` (the ambiguity rule, `associated-types.legality-6`).
     Otherwise, since RFC-0082 section 3a declined a qualified projection, the row is named through an equality
     binding: `T: Discard<Effects = E>` with a row binder `E`, and the row lists `E`. So
     `fun dispose(b: Box<Guard<'d>>) effects .{ Box<Guard<'d>>::Effects } {}` is complete and names nothing elided.

## Decision

**Outcome:** *(pending)*
