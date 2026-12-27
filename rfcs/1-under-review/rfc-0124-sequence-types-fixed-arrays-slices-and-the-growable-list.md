---
id: rfc-0124
title: "Sequence Types: Fixed Arrays, Slices, and the Growable List"
date: '2026-07-25'
status: under-review
updated: '2026-12-15'
tracking: 'https://github.com/metel-lang/metel-core/issues/1292'
bucket: core
---

> **Open Question 6 split out to RFC-0133, 2026-08-13 — and that is what unblocks this
> RFC.** This document bundled two questions with fundamentally different tractability.
> OQ1/OQ2/OQ4/OQ5 (mutable-slice spelling, the RFC-0067 dependency, `Value::Array`'s
> representation, sequencing) all become actionable at a **known point** — when RFC-0067
> settles, targeted ~v0.19.1. OQ6 (can `List<T>` be written in Metel source) has **no
> known path**: two of its five prerequisites have no owning RFC at all. Carrying both
> meant this RFC could neither be accepted — OQ2 is a stated precondition for its own
> acceptance — nor scheduled, since OQ6 had no schedulable content. It sat `0-draft` and
> untargeted from 2026-07-25 as a direct result.
>
> **This RFC's remaining scope is the slice half**, and its path is now clear rather than
> indefinite: settle OQ2's RFC-0067 dependency (the acceptance precondition), then OQ1's
> mutable-slice spelling. OQ3 is answered by citation (RFC-0132 §3); OQ4 is being decided
> in `metel-core#277`, which owns the representation change. The title's "and the Growable
> List" is retained as history. (RFC-0133 was merged back as a short note in Open Question 6 on 2026-12-04, outside
> this RFC's scope.)
>
> Same split performed on RFC-0092 → RFC-0132 the same day, and on RFC-0012 →
> RFC-0092/0093/0094/0095 before that. Third instance of one pattern: a tractable piece
> trapped in a document with an intractable piece does not get worked on.

> **Marked temporary and incomplete, 2026-08-03.** Nothing in the RFC record before this
> note stated, in so many words, that Metel's current three-way sequence-type split
> (`[T; N]` / `T[]` / `List<T>`) is temporary or incomplete — the closest is this RFC
> itself, still `draft`, with no `target`. This note exists to make that explicit and
> durably tracked, independent of whether or when this RFC is ever accepted.
> **`List<T>` today is 100% native/Rust-backed**: every primitive operation in
> `stdlib/core.mtl` (`new`, `push`, `pop`, `get`, `set`, `as_slice`) is
> `native(@std.core.list_*)`, backed by `Value::Array(Rc<RefCell<Vec<Value>>>)` in the
> evaluator (`src/evaluator/mod.rs`, `src/evaluator/builtins.rs`) — zero Metel-source
> implementation of any kind, not even the growth logic. This is not asserted here as the
> intended final shape; it is recorded because nothing in the accepted design record yet
> supplies what a from-Metel `List` would need to exist instead. See Open Question 6
> below, added the same day, for exactly what is missing and in what order it would need
> to be solved. **This is deliberately not being resolved or shipped in v0.12.0** — no
> `target` is set on this RFC, and none should be inferred from RFC-0126 or anything else
> shipping nearby. The only thing this note commits to is that the gap is now named and
> cited in one place, rather than silently carried forward as an unstated implementation
> detail. Read together with the corrected RFC-0067 citation below (References) and
> RFC-0126's own 2026-08-03 correction note.

> **Narrowed 2026-07-27.** The role assignment this RFC argued for — `T[]` is a non-owning,
> immutable, `Copy` borrowed view — turned out to already be settled (RFC-0054 said so in
> `4-implemented`; nothing in this RFC's own prior-art survey found a live alternative), so
> it was split out as **RFC-0126** rather than left waiting on the questions below. This RFC
> now covers only what RFC-0126 does not decide: a mutable-slice spelling, the exact RFC-0067
> lifetime-anchor dependency, `[T; N]` const generics, evaluator representation, and release
> sequencing. Read RFC-0126 first — this document assumes its decision.

> **Status — under review (2026-09-01).** Slice half only after the OQ6/RFC-0133 and RFC-0126 splits; path to acceptance is now RFC-0067 (OQ2) then the mutable-slice spelling (OQ1).

> **Scope assessed as low strategic priority, 2026-09-28.** This RFC's full remaining chain
> — RFC-0067 lifetime anchors, RFC-0122 borrow checking, and (per Open Question 7 below) a
> `Sized`/unsized kind distinction, generalized unsizing coercions, and allocator-backed
> dynamic-sized allocation for a `Box<[T]>`-equivalent — was reviewed end to end and judged
> to carry too many prerequisites, spanning multiple RFCs and milestones out to v0.17.0+, to
> be a near-term focus: `T[]` matching Rust's reference/unsized-kind model in full is not a
> Metel-defining feature under current strategic objectives. This is a priority call, not a
> design reversal — nothing above resolves differently because of it, and it does not affect
> **`metel-core#1296`** (unannotated array literals incorrectly inferring `T[]` instead of
> `[T; N]`), which is a plain implementation bug against the already-`4-implemented`
> RFC-0126, unrelated to this RFC's own open questions.

> **Interim model adopted, 2026-09-29.** The low-priority call above does not mean `T[]`'s
> lifetime story stays an undocumented gap in the meantime. Open Question 2's sub-question
> now states explicitly: `T[]` ships and stays Zig-model (bare, `Copy`, no compile-time
> lifetime enforcement, safe today only because `Value::Array` is reference-counted) as
> the deliberate interim design, with Rust's anchor-checked model named as the explicit
> target for whenever RFC-0067 lands — not a silent shortfall discoverable only by reading
> `GAP-OWNERSHIP-001`. See Open Question 2 below.

> **Status — draft (2026-12-04).** It waits. An RFC is under review only while it is being settled (PROCESS.md).

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15)

## Summary

Metel has three sequence types — `[T; N]`, `T[]`, and `List<T>`. RFC-0126 settled the role
assignment (`T[]` is a borrowed view, `Copy`, produced only by borrowing; array literals type
as `[T; N]`). What that RFC left open, and what this one is now scoped to:

| open question | status here |
|---|---|
| Is there a mutable slice, and how is it spelled? | **follows from OQ2, 2026-12-25**: `&var [T]` — §Open Questions 1 |
| Exact dependency on RFC-0067's lifetime anchors | **decided 2026-12-25**: option (a), `&[T]` over an unsized `[T]` (RFC-0172) — §Open Questions 2 |
| Does `[T; N]: Copy` need const generics to leave the typechecker's hardcoded case (#263)? | **answered 2026-08-13 by RFC-0132 §3** — §Open Questions 3 |
| `Value::Array`'s evaluator representation | open — §Open Questions 4 |
| Release sequencing against #579 and #267 | open — §Open Questions 5 |
| Can `List<T>` ever be built from `[T; N]`/`T[]` alone, or is native backing structurally permanent? | tracked by metel-core#276, not a question of this RFC — §Open Questions 6 |
| Does `T[]` need a sigil, or gain lifetime-checking while staying bare? | **added 2026-09-28; staged 2026-09-29** — interim answered: bare, Zig-model, unchecked; **final choice decided 2026-12-25**: option (a), `&[T]` — sub-question of §Open Questions 2 |
| What would `@a [T]` (Metel's `Box<[T]>` analogue) additionally require? | **answered 2026-12-25** by RFC-0172 sections 3 and 5, as `Box<[T]>`, whose rules are RFC-0289 section 6 since 2026-12-26 — §Open Questions 7 |

---

## Motivation

RFC-0126 already argues the case for the view/`Copy` role assignment and the measured
migration cost — that material is not repeated here. What remains is genuinely undecided,
and none of it blocks accepting RFC-0126 on its own: a mutable-slice spelling can be added
later without revisiting whether `T[]` is `Copy`; the RFC-0067 dependency affects *when*
slices can be proven sound, not *what* they are; `[T; N]`'s const-generic story is orthogonal
to `T[]` entirely; representation is an evaluator detail; and sequencing is scheduling.

**RFC-0122 has an open question about "observability on a cloning evaluator."** Same root
cause as this RFC's neighbourhood, reached from the borrow checker's side — RFC-0126 landing
narrows it, but the lifetime-anchor dependency below (Open Question 2) is what actually
resolves it.

---

## Prior art (extended from RFC-0126)

RFC-0126 §Prior art already established that every language in Metel's neighbourhood
converges on fixed/view/growable, with growable living in the library. What that table
didn't ask is *what the growable one is built on* — extending it with that column is
directly relevant to Open Question 6 below:

| | fixed | view | growable | what the growable one is built on |
|---|---|---|---|---|
| **Rust** | `[T; N]` value, `Copy` if `T: Copy` | `&[T]` borrowed fat pointer, `Copy` | `Vec<T>` — std, owns, affine, `Drop` | `RawVec<T, A>` — capacity/growth logic factored out of `Vec` itself, generic over an `Allocator` type parameter (`Global` by default, but a real, substitutable parameter, not hidden) |
| **Zig** | `[N]T` value | `[]T` fat pointer view | `std.ArrayList(T)` — std | holds an explicit `Allocator` handle, set at `.init(allocator)` and threaded through every growth call (the exact allocator-storage shape has varied across Zig versions — flagging this as the one detail here not independently re-verified against a specific release; the structural point, an explicit allocator parameter rather than an implicit global one, holds either way) |
| **C++** | `T[N]`, `std::array` | `std::span` (C++20) | `std::vector<T, Allocator = std::allocator<T>>` | allocator-aware since C++98 — the allocator is the vector's second template parameter, defaulted but always present, and every growth operation is specified in terms of `Allocator::allocate`/`deallocate` |

**The pattern that matters for Open Question 6:** in every one of these, the growable
container's *storage growth* is factored out into a distinct, explicit allocator
abstraction — never resolved by the fixed-size or view types themselves, and never
implicit-global-only by default. This is the same shape RFC-0063 was reaching for (the
`Alloc` aspect, `@a T`; refused, and the owning pointer is now `Box<T, A>`, RFC-0289 and RFC-0143 section 9.4) — but, checked directly, RFC-0063 only specifies single-value
allocation, never the batch/geometric-growth allocation this table shows every comparable
`List`-equivalent actually needs. That gap is Open Question 6(c) below.

---

## Open Questions

1. **Is there a mutable slice, and how is it spelled?** *(Follows from open question 2's answer, 2026-12-25: with `[T]`
   unsized, `&var [T]` is a `RefVar<'a, [T]>` like any exclusive reference, so the mutable slice exists and is spelled
   so. What stays open here is only `split_at_mut` and its kin, below.)* `&var`-flavoured, or does mutation
   require going through `List<T>`? RFC-0045's `&var`-on-field-paths and RFC-0110's explicit
   dereference are the neighbouring decisions. RFC-0126 makes `T[]` immutable outright; this
   question is only about whether a *separate* mutable-view type is worth adding, not about
   reopening that immutability.

   **Rust precedent, added 2026-10-01.** Rust's `&mut [T]` is the direct analogue: a fat
   pointer (pointer + length) with exclusive, non-`Copy` borrow semantics, distinct from
   `&[T]`'s shared, `Copy` one — the same split Metel already draws for `&T`/`&var T`, so
   `&var [T]` is the natural spelling by that existing convention, not a new one. Two
   properties of Rust's version carry over directly:

   - **Exclusivity is enforced at the type level, not just spelled.** Only one `&mut [T]`
     (and no concurrent `&[T]`) may alias the same backing storage at a time. For `&var [T]`
     to be a real guarantee rather than a second unchecked spelling sitting next to today's
     bare `T[]`, it needs the same anchor-checking Open Question 2 above already requires
     for `[T]` itself — a mutable slice gets no separate path to soundness.
   - **Length stays fixed at borrow time.** `&mut [T]` cannot grow or shrink its referent,
     matching this RFC's existing split: element mutation goes through the view,
     growth/reallocation stays `List<T>`'s job. Mutability of elements does not move that
     boundary.

   One pattern worth carrying forward once `&var [T]` exists, not deciding now:
   `split_at_mut`, which splits one exclusive slice into two disjoint exclusive sub-slices
   without violating exclusivity, since the two halves are provably non-overlapping.
   Disjoint partial mutation of one list (e.g. divide-and-conquer over its two halves) is
   common enough that whole-slice exclusivity alone won't serve it; Metel would want an
   equivalent eventually, but it is downstream of `&var [T]` existing at all, not a blocker
   for this question.
2. **What is the relationship to RFC-0067's lifetime anchors?** *(Spelling sub-question decided 2026-12-25 (language
   owner): option (a). `[T]` is unsized, as RFC-0172 (rewritten 2026-12-25) specifies, and a slice is `&[T]` or
   `&var [T]`; the bare `T[]` view of the interim model below ends when RFC-0172 is integrated, and a tool rewrites
   the corpus (RFC-0172 section 6).)* *(Origin part answered 2026-12-21, Memory model
   settlement: a slice reference is `&('a) [T]`, std's `Ref<'a, [T]>` with `[T]` unsized (RFC-0172), and its origin is
   its anchor like any reference's (RFC-0067 sections 1 and 8); `T[]` is checked as a `Copy` shared reference
   (RFC-0122 section 8). The spelling sub-question below stays with this RFC.)* A slice is the first type
   whose validity is scoped to another value's lifetime. This RFC probably *depends* on
   RFC-0067 rather than merely touching it — confirming that is a precondition for this
   RFC's own acceptance, independent of RFC-0126, which does not require it (a `Copy` view's
   validity story can be as simple as "elaborated code never outlives the loop that borrowed
   it" until this question is answered).

   **Sub-question, added 2026-09-28, staged answer added 2026-09-29 — does `T[]` need a
   sigil, or does it stay bare and gain lifetime-checking implicitly?** There are two
   distinct ways to attach an anchor to `T[]`, not one, and this RFC now adopts them in
   sequence rather than picking once:

   **Now — Zig's model, adopted deliberately.** `T[]` (`[T]` per RFC-0171) stays bare: a
   fat-pointer view with **no compile-time lifetime enforcement**, exactly like Zig's
   `[]T`. This is not a placeholder standing in for "not implemented yet" — it is the
   stated interim design, matching what the interpreter already does: `Value::Array` is
   `Rc<RefCell<Vec<Value>>>`, so a `T[]` view keeps its backing storage alive by reference
   counting regardless of what the type system can prove about scoping, the same way
   Zig's slices rely on the programmer (or, here, the runtime) rather than a compile-time
   check. `GAP-OWNERSHIP-001` tracks this explicitly, with a reproduced example of a
   `T[]` borrowed from a function-local, stored in a struct field, and returned from the
   function that borrowed it — typechecks and runs cleanly, with or without
   `--move-check`, today. **No sigil, no ban: `T[]`-typed struct fields are legal now**,
   same as `&T`/`&var T` ones (RFC-0122 §2d dropped the plan to reject those, 2026-09-29,
   for the identical reason — the `Rc` backing already makes the stored case memory-safe,
   just not yet lifetime-checked).

   **Later — Rust's model, the explicitly planned target, not a silent gap.** Once
   RFC-0067 (Lifetime Anchors) exists, `(a)` and `(b)` below are the two ways to attach
   real static checking on top of the still-bare spelling above:

   **(a) Sigil requirement, Rust-exact.** Introduce an unsized `[T]` payload type — cannot
   be a bare field, local, or return type on its own — and require every use site to spell
   the borrow explicitly, `&[T]` / `&var [T]`, through the existing
   `Reference`/`MutReference` machinery RFC-0067a already established. This reopens
   RFC-0171's freshly `2-accepted` spelling (`[T]` / `[T; N]`, no sigil) before it
   integrates, or lands as a second syntax break on top of it later.

   **(b) Implicit reference semantics, no spelling change.** `T[]` stays bare, but is
   defined in the type system as inherently carrying a region/lifetime the same way `&T`
   will once anchors exist — checked identically, without a written sigil. This matches
   the "now" posture's spelling exactly, so it is the lower-migration-cost option if (a)'s
   `Box<[T]>`-composability motivation (below) does not apply here.

   What decides between them for Rust — needing `[T]` to compose with more than one pointer
   kind, especially `Box<[T]>` for an owned-but-non-growable heap buffer — may not apply the
   same way here, since `List<T>` already fills "owned, heap, growable" without a separate
   unsized-payload type underneath it. See Open Question 7 for what `(a)`'s `Box<[T]>`
   analogue would additionally require regardless of which way this resolves.

   This question is genuinely deferred, not resolved: choosing (a) vs. (b) still needs
   RFC-0067 to exist first, and nothing above picks between them. What is no longer open
   is whether the interim state is acceptable to ship — it already has shipped, and this
   section now says so plainly instead of leaving it an implicit gap discoverable only by
   trying to write the rejection and finding none exists.
3. **Does `[T; N]` need const-generic `N`?** Today only literal arities parse — measured
   2026-07-25, `extend<T: Copy> [T; 2]: Copy;` works and `[T; N]` does not. Without const
   generics, "fixed arrays are `Copy` when their elements are" cannot be written in stdlib
   and stays hardcoded (#263), the same situation #581 and RFC-0061 describe for structural
   impls. Unaffected by RFC-0126, which changes `T[]`'s role, not `[T; N]`'s.
   **Answered by reference, 2026-08-13 — yes, and the mechanism now has an RFC.**
   **RFC-0132 §3** (Comptime Execution Model) specifies comptime-known non-type generic
   parameters — `extend<T: Copy, comptime N: u64> [T; N]: Copy;` — which is exactly what
   this question asks for and what RFC-0053 deferred to "a future RFC." This question
   therefore resolves by citation rather than needing design work here. Two caveats worth
   carrying: RFC-0132 §3.1 spells it `comptime N: u64`, **not** RFC-0053's guessed
   `<const N: u64>` (deliberate — Metel takes Zig's staging model, so `comptime` and
   `const` would be two words for one concept); and RFC-0132 §3.4 excludes computed
   arities (`[T; N + 1]`), which nothing in this RFC needs. See also RFC-0132 OQ5, which
   asked whether the array half of #263 is genuinely unblocked by §3 alone or also needs
   RFC-0061's structural-impl machinery — checked against the built interpreter and found
   already fixed (GitHub #581 and #239, not the stale Codeberg "#296/#353" this sentence
   itself cited until this correction), narrowing but not fully closing that risk. RFC-0132
   OQ6 is the dependency in the reverse direction: if this
   RFC revisits `[T; N]`'s role more broadly, §3 should follow that rather than precede it.
4. **Is `Value::Array`'s `Rc<RefCell<Vec>>` representation retained?** A borrowed slice needs
   no refcounting. Keeping it may simplify the tree-walking evaluator, at the cost of
   representing something the type system would no longer admit once RFC-0126 lands.
5. **Which release, and in what order against #579/#267?** RFC-0126's migration argues for
   landing early (it unblocks six of #267's fixtures directly); the dependency on RFC-0067
   (Open Question 2 above) argues for later, at least for a mutable-slice variant. The
   sequencing decision that matters is against **#579**, since move checking is what would
   otherwise bake in the pre-RFC-0126 model permanently.
6. **Not a question of this RFC: a `List<T>` written in Metel.** *(Merged from RFC-0133 on 2026-12-04. Tracked by
   metel-core#276, and it does not block acceptance here.)* `List<T>` is implemented natively. A version in Metel needs, in
   this order:

   - A buffer whose size is known only at run time. `[T; N]` cannot be it, because `N` is a compile-time constant by design
     (RFC-0053), also as a `comptime` parameter. `[T]` cannot be it either, because it owns nothing.
   - Allocation of such a buffer. RFC-0143 proposes it. RFC-0063, often cited for this, covered single values only and is
     refused.
   - The same operation in the interpreter, where a list grows through the host's own vector.
   - Origins (RFC-0067, on top of RFC-0122), so that a slice of the list cannot outlive its buffer.

   Rust (`RawVec<T, A>`), Zig (`ArrayList` with an explicit allocator) and C++ (`vector<T, Allocator>`) all keep the growth of
   storage in a separate allocator abstraction. Staying native for good is a legitimate answer too, and nobody has
   decided it.
7. *(Answered 2026-12-25 by RFC-0172's rewrite: `Box<[T]>` through `CoerceUnsized` and the unsizing conversion, its
   sections 3 and 5; dynamic-size allocation stays with RFC-0143. Since 2026-12-26 the rules for `Box<[T]>` are
   RFC-0289 section 6. The text below is kept as history.)*
   **Added 2026-09-28 — what would composability with a pointer/allocator type need,
   the way Rust's `[T]` composes under `&[T]`, `Box<[T]>`, `Rc<[T]>`, and `Arc<[T]>`?**
   Metel has no `Box<T>` generic; the nearest analogue is `@a T` (RFC-0063), a built-in
   allocator-tagged pointer type, so the concrete target would be `@a [T]` rather than a
   literal `Box<[T]>`. Checked directly (2026-09-28): no `Sized`/`?Sized`-equivalent kind
   distinction exists anywhere in `metel-frontend`'s type checker, and no `Box` stdlib type
   exists. Beyond Open Question 2's anchor dependency, `@a [T]` would additionally need:

   - **A `Sized`/unsized kind distinction**, entirely absent today. Without it there is no
     way to express "`[T]` may appear as `@a [T]`'s payload but not as a bare field/local" —
     this is the foundational piece, prior to anything else in this list.
   - **A generalized unsizing coercion.** Today's only instance is the one hardcoded check
     for `[T; N] → T[]` (RFC-0053/RFC-0126,
     `reject_dynamic_array_where_sized_expected` in
     `metel-frontend/src/pipeline/type_checking/construction/mod.rs`), not a mechanism that
     composes *through* a wrapper type — coercing `@a [T; N] → @a [T]` means synthesizing the
     fat pointer's length at the coercion site, under the pointer, which nothing today does.
   - **Dynamic-layout allocation**, sized by a runtime length rather than a compile-time
     `size_of::<T>()`. This is the identical primitive that is missing for
     `List<T>`'s own growth (its two prerequisites "have no owning RFC at all" — Open
     Question 6 above) — the same gap, reachable from a different angle.
   - **`Drop` running with that length available at deallocation time**, to free the right
     byte count and run the right number of element destructors. Blocked on
     `LIMIT-EVALUATION-005` (destructor invocation is not implemented at all yet, planned
     v0.15.0) independent of arrays entirely.

   One asymmetry favors Metel over a from-scratch Rust-style design: `@a T` is already a
   built-in pointer-shaped type constructor, not an ordinary generic struct wearing an
   opt-in `?Sized` bound the way `Box<T>` is — the "does the type system know this wrapper is
   a pointer" half of the problem Rust solves with a trait bound is already true by
   construction for `@a T`.

   See the RFC-level scope note above: this whole composability question is deliberately not
   being pursued as a near-term priority.
8. **Added 2026-12-23 — the drop fact of `List<T>`'s buffer.** Drop checking trusts std's storage types to use, when
   dropped, only what dropping their elements uses (`spec.ownership.borrow-checking.liveness.legality-4`, RFC-0122). This
   RFC declares that fact for `List<T>`'s element buffer in the global heap, which the spec states today
   (`liveness.legality-4` is limited to the global heap; a buffer in another allocator stays a type whose destruction
   is not known, RFC-0143 open question 10). A further buffer type std exposes for user containers to build on with no
   `deinit` of their own (metel-core#276) gets the fact only by a declaration of its own, naming the type and its
   allocator: a buffer of `i64` over a borrowed arena must not have an empty drop-use set, or a reset could free its
   storage before its release code runs. The field's declared type (`[T]`) does not decide it: the storage clause
   applies first (`liveness.legality-2`, clause 1). **Proposed 2026-12-24 (RFC-0143 section 6.4):** `List<T, A>` holds
   an `OwnedBuffer<T, A>` and has no `deinit`. It is checked by its fields, and the fact becomes an instance of one rule:
   the buffer uses what dropping its `T`s uses plus `A`'s anchors. So an arena buffer of `i64` uses the arena's
   anchor, and no per-type declaration is needed.
9. **Added 2026-12-27 (from RFC-0277 section 4a) — does `a[i]` keep panicking?** The integrated spec panics on an
   out-of-bounds `a[i]` and `(*s)[a..b]` (`types/arrays.md`). RFC-0277 gives text no `[]` that can fail, and proposes
   to RFC-0011 that every `Index` be a total place, with fallible access through `get` and `get_var`. Applied here,
   `a[i]` with a plain `u64` would go away: it would stay for a literal on a `[T; N]` (checked when compiling, with
   comptime sizes), and later for an index carrying the array's brand (RFC-0279) or proved by a contract, and every
   other access would be `a.get(i)`, with `.yolo()` for a deliberate panic; a range, `&(*s)[i..j]`, would become
   `s.get(i..j) -> Option<&[T]>` and `get_var`. Keeping the panic for arrays would make built-in array and slice
   indexing an exception to RFC-0011's total `Index`, stated there. That is a break in integrated text and in
   most programs; this RFC decides whether to take it, keep the panic, or keep it for arrays and refuse it for text.

---

## References

- **RFC-0126 (T[] as a Copy Borrowed View), `4-implemented` (#593)** — split from this RFC;
  the role assignment, prior art, and migration-cost estimate live there. Its implementation
  is concrete evidence for this RFC's own Open Question 1 below: `int_01_statistics.mtl`'s
  bubble sort needed a real algorithm rewrite, not just a retype, because no mutable-slice
  spelling exists yet.
- RFC-0054 (Standard `List<T>` Type), `4-implemented` — assigned growth to `List<T>` and
  declared `T[]` the immutable read-only view; RFC-0126 is that assignment taken at face
  value.
- RFC-0071 (Ownership and Move Semantics), `3-integrated` — §2's `Copy` rules are what
  RFC-0126 unblocks.
- RFC-0122 (Borrow Checking), `1-under-review`, target v0.19.0 — shares the cloning-evaluator problem; Open Question 2 here is its likely
  resolution path. `#847`'s own scope explicitly lists "escape and outlives checking for
  locals, parameters, returns, reborrows and closures," directly reaching Open Question 2's
  escaping-`T[]` example.
- `GAP-OWNERSHIP-001`, extended 2026-09-28 and again 2026-09-29 — documents the
  escaping-reference/escaping-`T[]` hole (Open Question 2) as a known, tracked gap,
  explicitly resolving against both RFC-0122 (local borrows) and RFC-0067 (stored
  references, including `T[]` and reference-typed struct/enum fields).
- `metel-core#274` — now scoped to adding static stored-reference checking once RFC-0067
  exists (revised 2026-09-29; previously an interim ban on reference-typed struct/enum
  fields that was never implemented — see RFC-0122 §2d), cited in Open Question 2,
  pending the same RFC-0067 dependency this RFC has.
- `LIMIT-EVALUATION-005` — destructor invocation not implemented, cited in Open Question 7
  as a prerequisite for the `Drop` handling of `@a [T]`, now `Box<[T]>` (RFC-0289 section 6), independent of arrays.
- RFC-0067 (Lifetime Anchors), `1-under-review` (reverted from `2-accepted` 2026-08-02;
  corrected here 2026-08-03 — this line and RFC-0126's own References both cited the
  stale status) — the likely dependency for slice validity (Open Question 2) and, more
  deeply, for Open Question 6(e). Now blocked on RFC-0122 settling first; implementation
  targeted v0.19.1, not before.
- RFC-0063 (Allocator Handles), `2-accepted` — **not, on inspection, where a `List<T>`'s
  buffer comes from** (corrected 2026-08-03: RFC-0063 never mentions `List`, and its
  specified surface is single-value allocation only; its own §9 items 3-4 call the
  `Alloc.alloc` signature "undecided and unspecified" and state no lower-level primitive
  layer exists for custom allocators at all). Cited here only as the nearest existing
  design a batch/buffer-allocation primitive would need to extend — see Open
  Question 6(c).
- Issues #579 (sequencing, Open Question 5), #581 (structural impls, related to Open
  Question 3 via the `[T; N]` blanket), #263 (`[T; N]`'s hardcoded `Copy` rule, Open
  Question 3).

---

## Decision

**Outcome:** *(pending)*
**Target:** *(set when accepted)*
