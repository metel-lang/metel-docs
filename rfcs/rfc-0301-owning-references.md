---
id: rfc-0301
title: "Owning References"
date: '2026-12-21'
status: draft
bucket: core
---

> **Draft (2026-12-21).** Moved out of RFC-0289 (its former open question 8) and RFC-0067 (a deferred alternative), where
> it was recorded the same day. Its design belongs to the v0.18.0 Drop and partial moves stage, which owns moved-out
> states and drop flags; nothing in RFC-0067 or RFC-0289 depends on it. All syntax is illustrative. Nothing here is
> accepted or implemented.

> **Option C added (language owner, 2026-12-26).** Section 6 gains a third arena option: arenas return
> `Box<T, ArenaRef<'(arena)>>`, and any `OwnsTarget` owner converts to `&own T` where one is expected, borrowing the
> owner kept as a statement temporary; `Box::into_own` gives the storage back to the allocator and returns an owning
> reference anchored by it, `&own(arena) T` for an arena. It came out of the RFC-0289 discussion of a reference-looking
> spelling to replace the refused `@a T`. *(Revised the same day: a first version chose between the two by an allocator
> marker, `ReleasesNothing`, which was dropped.)*

## Summary

A third reference mode beside `&(a) T` and `&var(a) T`: the owning reference `&own(a) T`. It owns the value it points to
and borrows the storage the value sits in. Ownership passes when it is made; the storage stays lent until it ends.

```metel
fun run(job: &own dyn Job) { job.call_once(); }   // takes an unsized value by ownership, with no allocation

let j := Tick(n = 3);
run(&own j);                 // `j` is moved out from here on; it may be assigned again

let b := Box::new(Tick(n = 4));
run(&own *b);                // the value leaves the box; `b` frees its allocation at scope end and drops nothing
```

It desugars to std's `RefOwn<'a, T>` with the lang key `ref_own` (RFC-0249), as `&(a) T` desugars to `Ref<'a, T>`
(RFC-0067 section 1).

---

## Motivation

1. **There is no way to hand over an unsized value without allocating.** A `dyn Job` called once (RFC-0232, rule 7) needs
   an owned object, and under RFC-0274 section 8 (option B) an owned `dyn A` is a `Box<dyn A>`. A closure made on the stack
   and called once by its callee has to be boxed for that.
2. **Moving out of a box is either a rule for one type or impossible.** RFC-0289 section 3 refuses `let v := *b` for a
   `T` that is not `Copy`, because allowing it is a move-checker rule for `Box` alone (its open question 1). Rust has
   that rule.
3. **An arena box is two spellings for one thing.** `Box<T, ArenaRef<'(arena)>>` (RFC-0143 section 9.4) is one pointer,
   drops its value, frees nothing, and holds a loan on the arena. It owns the value and borrows the storage.
4. **Generic code cannot take "an owned value wherever it lives."** A parameter is either by value (moved into the
   callee's frame, sized) or a box (allocated, with an allocator parameter). `x: &own T` would accept a value on the
   stack, in a box or in an arena.

---

## Proposal

### 1. The type

| Sugar | Named form | Owns the value | Owns the storage | `Copy` |
|---|---|---|---|---|
| `&(a) T` | `Ref<'a, T>` | no | no | yes |
| `&var(a) T` | `RefVar<'a, T>` | no; must leave a value in place | no | no |
| `&own(a) T` | `RefOwn<'a, T>` | yes | no; borrowed from `a` | no |

```metel
@lang::ref_own pub struct RefOwn<'a, T: ~Sized> { ptr: *mut T }
```

`own` after `&` is a mode as `var` is, and `&own(` starts an anchor list by the rule of RFC-0067 section 1. With the
anchor elided, `&own T` takes the anchors of RFC-0067 section 7. `T` may be unsized: `&own dyn A` and `&own [T]` carry
the same metadata as `&dyn A` and `&[T]`.

### 2. Making one: ownership passes at once, the storage is lent

`&own p` takes an owned place `p`: a binding, a field of an owned place, or the content of an owning pointer (section 5).

- **Ownership passes when the reference is made.** From that point `p` counts as moved out, on every path, including a
  panic (section 7). The lender never drops `p`'s value again.
- **The storage is lent until the reference ends.** It is an exclusive loan on `p` (RFC-0122 sections 1 to 4): `p` cannot be
  read, written, borrowed, moved or reassigned while it lives.
- **After it ends, `p` is an uninitialized place.** It may be assigned again (`p = v`), as after a move.

A place behind `&` or `&var` is not owned, so `&own *r` for a reference `r` is an error, as `let v := *r` is.

### 3. Using one

| Operation | Written | Effect |
|---|---|---|
| move the value out | `let v := *r` | consumes `r`, which ends its loan; the lender's place is left uninitialized |
| drop it | end of scope, or `drop(r)` | drops the value in place, through `RefOwn`'s destructor; frees nothing |
| pass it on | `f(r)` | moves `r` |
| borrow through it | `&*r`, `&var *r` | borrows `r`, as for any reference |
| call a consuming method | `r.call_once()` | the receiver is `*r`, taken by ownership |

`RefOwn` is neither `Copy` nor `Clone`, and it is not reborrowed as owning: a second `&own *r` would be a second owner.

### 4. Unsized values

A by-value receiver is reachable through `&own`: a method that takes `self` is callable on `*r` where `r: &own dyn A`.
That is the owned object RFC-0232 rule 7 asks for, made from a value on the stack:

```metel
let tick := fun() { print("tick") };
run_once(&own tick as &own dyn CallOnce<(), ()>);   // no allocation; `tick` is moved out
```

RFC-0274 section 8 (option B) (an owned `dyn A` is a `Box<dyn A>`) keeps holding: a `dyn A` that must outlive its frame is
boxed. `&own dyn A` covers a value handed down the stack.

*(Moved from RFC-0172, 2026-12-26, language owner.)* `RefOwn<'a, T: ~Sized>` implements `CoerceUnsized` (RFC-0172
section 3a), with the contract RFC-0289 section 6 states for owning pointers.

**Handing over an unsized target.** `&own *b` moves the target out of an owning pointer without moving it in memory.
The holder ends it exactly once, by dropping it or passing it on, and frees no storage. `b` is empty from the handover
on. Its storage is released once, when `b` is dropped, by `deinit_emptied` (section 5), which reads the length or the
table from `b`'s metadata and drops nothing. An empty pointer to an unsized target cannot be refilled, since that needs
a whole assignment (RFC-0172 section 4). An owning reference to a linear target keeps the obligation, as RFC-0289
section 6 states for `Box`: packing a linear value into an `&own Dyn<A>` needs a linear existential, and an
`&own [T; N]` with a linear `T` does not convert to an `&own [T]` until an operation that consumes each element is
specified (RFC-0289 open question 9). When the holder drops an `&own [T]` and dropping one element panics, the
remaining elements are still dropped (RFC-0143 section 6.4); the storage stays the lender's, released by the owning
pointer's `deinit_emptied`.

### 5. Owning pointers provide one

```metel
pub aspect DerefOwn requires DerefVar {
    fun deref_own(&var self) -> &own(self) Self::Target;   // the target leaves; the container keeps its storage
    fun deinit_emptied(self);                               // drops the container whose target was moved out
}
extend<T: ~Sized, A: Dealloc> Box<T, A>: DerefOwn<Target = T>;
```

`&own *b` calls `deref_own`. From then on the move checker treats `*b` as a moved-out place inside `b`: `b` may be
written whole again (`*b = v`, which re-initializes it) or dropped, and a drop calls `deinit_emptied`, which frees the
allocation without dropping the target. `let v := *b` is `*(&own *b)`. This replaces RFC-0289 section 3's refusal with a
rule that any owning container may implement, not one for `Box`. The aspect's exact shape is open question 3.

`Box` is not an owning reference: it owns its allocation and frees it. It gives one out.

### 6. Arena allocation

`Box<T, ArenaRef<'(arena)>>` and `&own(arena) T` behave the same: one pointer, the value dropped at the end, nothing
freed, a loan on the arena that keeps it from being reset. Three choices:

| Option | Arena allocation returns | `Box<T, A>` is for |
|---|---|---|
| **A. One spelling** | `&own(arena) T` | allocators that free each object: the global heap, pools, slabs |
| **B. Both** | `Box<T, ArenaRef<'(arena)>>`, as RFC-0143 section 9.4 says; `&own *b` reaches it as an owning reference | every allocator |
| **C. A box, with a coercion to `&own`** | `Box<T, ArenaRef<'(arena)>>`; a box converts to `&own T` where one is expected | every allocator |

One spelling per construct favours A; it changes RFC-0143 section 9.4 for arenas and leaves its rules for the other
allocators as they are. B leaves section 9.4 unchanged. A makes an arena an allocator for containers (`List<T, A>`,
whose buffer allocates through it) but not for single values, and allocator-generic code
(`fun build<A: Alloc>() -> Box<Node, A>`) has to treat arenas apart. C keeps arenas an ordinary `A` everywhere and gives
the owning-reference reading where values are passed. Open question 1.

**Option C (added 2026-12-26, language owner).** A value of a type that implements `OwnsTarget` (RFC-0289 section 2a)
converts to `&own T` for its target `T` where an `&own T` is expected, at the positions of the unsizing conversion
(`spec.types.sized.unsizing.legality-1`) and one pointer deep. Ownership of the value passes to the reference, as for
`&own *b` (section 2): the box's target counts as moved out. Two operations, one implicit and one explicit:

1. **The implicit conversion borrows the owner, for every allocator.** The owner is kept as a temporary until the end of
   the enclosing statement, and the reference borrows it: `f(b)` for `f(x: &own T)` is `f(&own *tmp)`, after which `tmp`
   releases its storage, if its allocator frees any, and drops nothing. The reference cannot outlive the statement;
   returning or storing it is a borrow error, whose diagnostic suggests `Box::into_own` or keeping the `Box`. The rule
   asks nothing of the allocator.
2. **`Box::into_own(b: Box<T, A>) -> &own T` gives the storage to the allocator** (RFC-0143 section 9.4). The box is
   consumed without releasing its storage, and the reference is anchored by `A`'s anchors. For an arena,
   `Box<T, ArenaRef<'(arena)>>` becomes `&own(arena) T`, which may be returned or stored wherever the arena's loan
   allows, and the storage is reclaimed by the arena's reset. For the global heap the reference borrows from nothing and
   the storage is never freed, as Rust's `Box::leak`: safe, and visible because it is written. Unlike `Box::leak`, the
   value is not forgotten: the reference still drops it, and a linear value's obligation passes with it (section 8);
   only the storage is given up.

The implicit conversion is an aspect std implements, `@lang::coerce_own aspect CoerceOwn { }` for `OwnsTarget` types,
as `CoerceShared` is for `&var` to `&` (RFC-0242). It names no allocator, as `OwnsTarget` names no type, and it never
consumes storage authority, which only the written `into_own` does. It composes with unsizing: `Box<[T; N], A>`
reaches `&own [T]` through `RefOwn`'s `CoerceUnsized` (section 4).

The costs: another implicit conversion beside unsizing, `dyn` and `CoerceShared`; a temporary whose storage lives to the
end of the statement, a rule the spec has nowhere else; and an arena value that escapes as a reference is spelled, once,
with `into_own`. A linear target's obligation passes with the reference (section 8).

*(Revised 2026-12-26.)* A first version chose between the two by the allocator: a marker `ReleasesNothing` on release
capabilities made the implicit conversion consume an arena box and anchor the reference to the arena. It was dropped:
it described the allocation protocol rather than a pointer, unlike the other aspects here, and it made one implicit
conversion behave differently by allocator.

### 7. Panics

Ownership passes at section 2's first step, so a panic while the reference lives drops the value once: through the
reference's destructor, as the holder's scope unwinds (RFC-0283). The lender's place is already moved out on that path,
and its own unwinding does not drop it.

### 8. Forgetting and linear values

Forgetting an owning reference skips the value's drop. The place stays moved out and its storage is released when the
loan ends, so this is a leak, which is safe. A value that may not be discarded (RFC-0089, `T` without `Discard`) makes
`RefOwn<'a, T>` not `Discard` either: the obligation moves with the reference.

### 9. In Metel-Core

Core's owning pointer `own T` (RFC-0289 section 11) owns its allocation. An owning reference is Core's exclusive
borrow of the storage together with ownership of the contents, which λRust expresses as an `&uniq` borrow of a place
holding an `own` value; the formal model (RFC-0241) needs the moved-out state of the lender's place at creation.

---

## Prior art

| Language | Feature | Difference |
|---|---|---|
| **Rust** | `&move` / `&own`, proposed repeatedly and never adopted; `Box` moves out through `*b` by a rule for `Box` alone | This RFC makes the owning loan a mode and lets `Box` provide one |
| **C++** | rvalue references `T&&` | The moved-from object is still destroyed, so it must stay in a valid state; here the place is moved out |
| **Swift** | `consuming` parameters (SE-0377) | A parameter mode, not a type: it cannot be stored or returned |
| **Hylo** | `sink` parameters | The same, with mutable value semantics |
| **Mojo** | `owned` arguments and the `^` transfer | The same |
| **λRust** | `own` and `&uniq` | The model section 9 lowers to |

---

## Interactions

- **RFC-0067.** The reference family, its lang keys and its parsing; `&own(a)` takes an anchor list as `&var(a)` does.
- **RFC-0289.** `Box` provides an owning reference (section 5); arena boxes (section 6); its open questions 1 and 6.
- **RFC-0232.** The consuming call of rule 7 on an object made from a stack value (section 4).
- **RFC-0242.** `DerefOwn requires DerefVar` extends its `Deref` and `DerefVar`.
- **RFC-0274.** Opening an existential by value through `&own` (`&own exists<T: A> T`) without moving it out of its slot.
- **RFC-0283.** Panics while an owning reference lives (section 7).
- **RFC-0089.** `Discard` (section 8).
- **RFC-0261.** Explicit destructor suppression; `deinit_emptied` is a destructor that skips its target.

---

## Alternatives considered

1. **Moving out through `*b` for `Box` only, as Rust.** A move-checker rule for one type; RFC-0289 section 3 refuses it.
2. **Unsized values by value** (Rust's unsized function parameters). The callee receives a value whose storage the text
   does not show, and the caller's frame must hold it anyway.
3. **Parameter modes** (Swift, Hylo, Mojo). Cover passing, not storing or returning, and add a second set of rules
   beside references.
4. **C++ rvalue references.** The source must stay destructible, which needs a valid moved-from state for every type.
5. **No owning reference.** Box every value handed over unsized; keep `Box` the only owner of a pointed-to value.

---

## Open questions

1. Arena allocation: option A, B or C (section 6)? C, the language owner's direction (2026-12-26), keeps arenas an
   allocator parameter, adds the implicit `CoerceOwn` conversion (which borrows a statement temporary) and the explicit
   `Box::into_own` (which gives the storage to the allocator).
2. **Partial moves.** Is `&own (*r).field` allowed, leaving `*r` partially moved, so that `first(xs: &own [T]) -> T`
   drops the other elements? This belongs to the Drop and partial moves stage. *(2026-12-26.)* `RefOwn` meets
   `OwnsTarget`'s contract (RFC-0289 section 2a, as relaxed that day): it owns its value alone, the value does not move
   with the reference, and the lent storage stays valid while the reference lives. Implementing `OwnsTarget` would answer
   this question by RFC-0289 section 3's partial-move rule for nested places, with no rule for `RefOwn`; moving an
   element out of an `&own [T]` stays an error by the unsized-place rule, so `first` needs an operation of its own.
3. The shape of `DerefOwn` (section 5): a pair of methods, or a container state the move checker tracks for any type?
4. **The keyword.** `own` (Core's `own T`) or `move` (Rust's discussions)?
5. **An uninitialized reference** (`&out T`, a place to be initialized) for placement: a fourth mode, or a separate RFC?
6. Returning an owning reference from a function (`fun take(&var self) -> &own(self) T`): which anchors does it carry?

---

## Decision

**Outcome:** *(pending)*
