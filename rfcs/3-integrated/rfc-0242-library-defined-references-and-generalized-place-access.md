---
id: rfc-0242
title: "Library-Defined References: Dereference, Guards and Anchors"
date: '2026-11-17'
coverage:
  "1": { spec: "spec.ownership.dereference.deref-and-derefvar.legality-1", deferred: [{ ref: "metel-core#2439", what: "indexing through `Index` and `IndexVar`" }, { ref: "rfc-0289", what: "a `Box` keeps its own places" }, { ref: "rfc-0074", what: "`Rc` and `Arc` give `Deref` only" }] }
  "1a": { spec: "spec.ownership.dereference.acting-like-a-reference.legality-1" }
  "2": { kind: untestable, reason: "Guards are ordinary library values; the section gives library design, not a language rule." }
  "3": { kind: blocked, reason: "Arena dependents are boxes with an arena allocator, Box<T, A>, which RFC-0289 section 10.1 only directs and RFC-0143 specifies.", ref: "rfc-0143" }
  "4": { kind: blocked, reason: "Opened anchors enter the specification with RFC-0274.", ref: "rfc-0274" }
  "5": { kind: untestable, reason: "Proof obligations of trusted library code, stated in the formal model." }
  "6": { kind: untestable, reason: "Where the earlier draft went; no rule." }
  "7": { spec: "spec.types.anchors.reference-types.legality-1" }
  "8": { kind: untestable, reason: "The library forms that stand in at the first checker, B1; the rollout, not a rule." }
  "9": { kind: untestable, reason: "States that Metel-Core gains no construct; no rule." }
  "10": { kind: untestable, reason: "The order of the work; no rule." }
updated: '2026-12-22'
status: integrated
bucket: extended
tracking: 'https://github.com/metel-lang/metel-core/issues/2556'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2571'
impl_status: not-started
---

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15). Respelled
> 2026-12-21 for RFC-0067's merged anchors: `&('a) T` and `Guard<'m, T>`; a brand is an anchor opened at a binding,
> which holds no loans, and a dependent that needs a loan as well takes a second anchor. Prepared for acceptance
> 2026-12-21 (Memory model settlement): #2117 decided as option A (section 7), `Deref` replaces RFC-0080's, shared
> pointers give no unconditional `DerefVar`, section 4 follows RFC-0139's redesign, the B0 forms follow RFC-0067
> section 10, and the open questions are split (none blocks acceptance).

> **Status — accepted (2026-12-22).** Memory model settlement: #2117 option A, Deref and DerefVar, guards, anchors and brands; open questions decided (language owner, 2026-12-22)

> **Integration (2026-12-22).** Sections 1, 1a and 2 are in `reference/spec/ownership/dereference.md`, with the keys `deref`, `deref_var`, `reborrow` and `coerce_shared`. Indexing through `Index` and `IndexVar` (section 1) changes the indexing rules and enters with metel-core#2439; `Box` places with RFC-0289; sections 3 and 4 with RFC-0143, which specifies the arena allocator parameter of `Box`, and RFC-0274. The signature of section 1a's `map` is not
in the specification: it needs a callable type generic over an anchor, which RFC-0303 proposes.

> **Status — integrated (2026-12-22).** Spec text integrated 2026-12-22 (Memory model settlement)

## Summary

Libraries that manage storage (`Box`, `Rc`, `Gc`, cells, `Mutex`, arenas, the elements of a list) need two things from the
language:

1. **Handing out references.** Give the caller a reference to a place the library manages, and, for guards, run code
   when the access ends (release a lock, end a borrow count).
2. **Anchoring.** Keep storage valid while values that depend on it are live, and invalidate it (free, reset, collect) only
   when none are.

This RFC proposes that both are done with the language's own references and origins (RFC-0067, RFC-0122, RFC-0159), with
no reference kinds or validity effects of the library's own:

- **`Deref` returns a reference.** `fun deref(&self) -> &Self::Target` returns a reference whose origin is `self`'s.
  Auto-dereference, indexing and `Box`'s places go through it.
- **A library type can act like a reference.** Besides `Deref`, three aspects give it what a reference has: reborrowing,
  turning exclusive into shared, and borrowing one field through it.
- **A guard is a value that holds a reference.** `Mutex::lock` returns `Guard<'m, T>`, which borrows the mutex and releases
  it in its destructor. A guard that must not be leaked is linear (RFC-0089).
- **An anchor is a value its dependents borrow.** An arena box carries the origin of a shared borrow of its arena, so freeing
  or resetting the arena, which takes it exclusively, conflicts with every live box under the ordinary borrow rules.
- **An opened anchor is an identity, not a loan.** When dependents must be told apart by which anchor they came from
  (garbage-collected arenas, branded cells, keys checked against one arena), they carry the anchor opened at its binding
  (RFC-0291, RFC-0067 section 3), which holds no loans. A dependent that must also keep the anchor valid holds an
  ordinary loan of it in a second anchor parameter (RFC-0067 section 5).

```metel
fun total(m: &Mutex<List<i64>>) -> i64 {
    let items := m.lock();                          // Guard<'(m), List<i64>>, borrows `m`
    items.iter().sum()
}                                                   // the guard is dropped here and releases the lock

fun build() -> i64 {
    var arena := Arena::new();
    var first := arena.alloc(10);                   // Box<i64, ArenaRef<'(arena)>>: holds a shared loan of `arena`
    var second := arena.alloc(20);
    let a := &var *first;                           // through Box's `deref_var`; borrows `first`, not the arena
    let b := &var *second;                          // fine: a second owner, a second borrow
    *a += 1;
    // arena.reset();                               // error: `arena` is borrowed by `first` and `second`, still live
    *a + *b
}
```

`&T` and `&var T` (RFC-0067) remain the only reference types. A library does
not define new kinds of reference; it returns the existing ones, wraps them in guards that act like them, and anchors
storage with loans. Anchors are written as RFC-0067 sections 2 and 5 say.

This replaces the draft of 2026-11-18, which proposed compiler-tracked access witnesses, first-class custodians, storage
identities `@s` with `depends valid(@s)`, and a `revokes @s` effect. The language owner dropped `@s` on 2026-11-20
(metel-core#2116), which also asked for the universal access witness to be deferred. Section 6 says where each part of the
earlier draft went.

This RFC states the target design, with origins and stored references (B2). The first checker, B1, keeps references
second-class (RFC-0122 section 10); section 8 says what of this works under it. All syntax is illustrative. Nothing here is
accepted or implemented.

---

## Motivation

### Smart pointers and guards are library code

Every type that holds a value behind a pointer needs to give access to it: `Box`, `Rc`, `Gc`, a cell's content, a locked
mutex, a list element, an arena allocation. Today the compiler special-cases some of them (`Box`'s places in RFC-0289
section 2, list indexing), and `List::get` copies elements because it cannot hand out a reference (#2439). One aspect for
dereference and ordinary guard values let all of them, and user libraries, be written the same way.

### Handles need their storage to stay valid

An arena box and a collected handle depend on storage that someone else owns. The earlier draft named that storage `@s`
and checked a `revokes @s` effect. The borrow checker already tracks the same fact once a handle can carry an origin: a box
that holds a shared loan of its arena keeps the arena from being freed or reset, which are exclusive operations. No third
kind of identity is needed (#2116).

### What the earlier draft got right

Its abstract-machine statement stays the obligation of every trusted implementation (section 5): a safe reference to an
object needs, for its whole lifetime, that the object is **alive**, that its **location** is usable and stable, and that the
access is **permitted** by an authority that no overlapping access contradicts. This RFC keeps that obligation and drops the
proposal to make each part a first-class value checked by the compiler.

---

## Proposal

### 1. `Deref` and `DerefVar`

```metel
aspect Deref {
    unsized type Target;
    fun deref(&self) -> &Self::Target;
}

aspect DerefVar requires Deref {
    fun deref_var(&var self) -> &var Self::Target;
}
```

`unsized type` (RFC-0172 section 2c, 2026-12-25) lets the target be `[T]`, `str` or an existential.

- **Origins.** With elided origins (RFC-0067), the result borrows from `self`: `*rc` is valid while `rc` is borrowed, and
  `*b` exclusively borrows `b` while it is used.
- **Auto-dereference.** RFC-0110's selector auto-dereference uses these aspects: when a selector or method call needs a
  place of type `T` and the receiver's type has `Deref<Target = T>`, the compiler inserts `deref`, or `deref_var` for an
  exclusive use. `rc.value`, `gc.next.get()` and `b.field = 3` need no special case. Through `&T` and `&var T` (`Ref`,
  `RefVar`) and through a `Box`, auto-dereference is a place projection `(*p).f`, not a call, so disjoint fields stay
  disjoint (RFC-0122 sections 1 and 4).
- **Shared pointers give `Deref` only.** `Rc<T>` and `Arc<T>` implement `Deref` and not `DerefVar`: a value reached
  through several owners is changed through cells in a domain (RFC-0290), never through an exclusive dereference that
  would need a count check. `Box<T, A>`, guards and `RefVar` implement `DerefVar`.
- **This replaces RFC-0080's `Deref` and `DerefMut`** (its section 2), which RFC-0080 no longer specifies.
- **`Box` keeps its own places.** `*b` of a `Box` is a place, not a `deref_var` call, so `&var (*b).x` and `&var (*b).y`
  are disjoint as RFC-0289 section 2 says. Moving out through `*b` and partial moves stay RFC-0289's rules, since a box owns its value
  and a `Deref` implementer in general does not.
- **Indexing** is `Index` and `IndexVar` in the same shape (`fun index(&self, i: I) -> &Self::Output`), so `list[i]` and
  `List::get` return a reference instead of a copy (#2439).

### 1a. Acting like a reference

`Deref` lets a library type be read through. A reference can do three more things, and a library type that should be
used like one needs each of them:

| Ability | What it gives | Example |
|---|---|---|
| `Reborrow` | Passing the value lends it for the call instead of moving it, as an argument of type `&var T` does | `walk(v)` with a view `v: View<'a, T>` that holds a `&var`, then `v` is still usable |
| `CoerceShared` | An exclusive value is usable where its shared counterpart is expected, as `&var T` coerces to `&T` | a `View<'a, T>` passed where a `SharedView<'a, T>` is expected |
| Projection | Borrowing one field through the value gives the same kind of value over that field | `g.map(\|c\| &var c.count)` of a `Guard<'m, Counter>` is a `MappedGuard` over the field, which still releases the lock |

`Ref` and `RefVar`, the types `&T` and `&var T` desugar to (RFC-0067 section 1), have all three abilities through their
lang keys, and they remain the only types the borrow checker reasons about directly. Generic code that needs "something I
can read through" bounds on `Deref`.

- **`Reborrow` and `CoerceShared` are markers the compiler checks** (decided 2026-12-22): `extend<'a, T> View<'a, T>:
  Reborrow;` has no body. The compiler accepts it for a struct covariant in one anchor, **with no drop glue**, whose fields
  are each `Copy` or can be reborrowed (or shared, for `CoerceShared`, which names the shared counterpart, a struct with
  the same field names), and the inserted conversion
  is the field-wise reborrow. No user code runs at a conversion the source does not show. The destination of
  `CoerceShared` must have no drop glue either, and the conversion from the exclusive source to it is only this
  field-wise one. A type with a destructor, such
  as a guard, cannot be marked: the reborrowed copy would release what the original still holds. A guard is lent through
  its target, `bump(&var *g)`. A written method would need the same type with
  a shorter anchor in its signature, which aspects cannot name; Rust's reborrow traits take the same form.
- **Projection is a `map` method on each type**, as Rust's `Ref::map` and `MutexGuard::map`:
  `fun map<U>(self, f: once fun<'s>(&var('s) T) -> &var('s) U) -> MappedGuard<'m, T, U>`. It needs one thing the
  language does not have: a callable type generic over an anchor, `fun<'s>(..)`, so that `f` works for every anchor
  `map` lends it. RFC-0303 proposes that extension of RFC-0067's anchor parameters to callable types.
  A generic `Project` aspect, giving `g.count` field syntax, needs labels (RFC-0175) and generic associated types
  (RFC-0082 question 2), and is left to a later RFC.
- **A cell's field view** (`&Cell<'d, Point>` to `&Cell<'d, i64>`, structs and not enums, whose variant can change under
  the view) gives no access to the content, so it cannot be a closure over the content: it stays RFC-0290's own
  operation.

The reference types stay types, not aspects. An aspect's methods take `&self`, so a reference aspect would be defined in
terms of the reference it abstracts; and the borrow rules, which the checker enforces for the built-in types, would become
contracts that every implementation must prove (section 7, option B).

### 2. Guards

A guard is an ordinary value that holds a reference and does something when it is dropped:

```metel
struct Guard<'m, T> { mutex: &('m) Mutex<T> }

extend<T> Mutex<T> {
    fun lock(&self) -> Guard<T> {                               // anchor elided: borrows from `self`
        self.raw.acquire();
        Guard(mutex = self)
    }
}

extend<'m, T> Guard<'m, T>: DerefVar<Target = T> { .. }        // RFC-0026 inside; section 5 states what it must guarantee
extend<'m, T> Guard<'m, T>: Deinit { fun deinit(self) { self.mutex.raw.release(); } }
```

A guard can be stored, returned and passed on like any value
with an origin, and released early with `discard(guard)`.

**Leaks.** A guard that is never dropped never releases. A guard is `Discard`, and so dropped at the end of its scope or
early by `discard(g)`, unless a leak would make the library unsound. A lock or a borrow count that is leaked stays held: a
deadlock or a run-time failure, not undefined behaviour. A guard whose ending is needed for soundness is linear
(RFC-0089): it is not `Discard`, it is never dropped implicitly (it cannot be passed to `discard` or held in an `Rc`),
and it is ended by a method its type defines. The example is a scope of fibers that borrow local data, whose ending joins
them:

```metel
let scope := fibers::scope();        // linear: its ending joins the fibers
scope.spawn([&data] || { .. });      // the fiber borrows `data`
scope.join();                        // the ending; leaving the block without it is an error
```

On a panic the scope is still ended, by unwinding (RFC-0089). Since safe code cannot leak it, the fibers cannot outlive
`data`: the guarantee whose absence made Rust's `thread::scoped` unsound (the "leakpocalypse").

**Computed places are guards.** A place that needs code after it changes, such as a field whose update must re-establish
an invariant, is offered as a method returning a guard: the guard dereferences to the place and does the follow-up when
it is dropped (`*rect.width_var() += 1.0`). No accessor coroutine is added. Field syntax for such a place
(`rect.width += 1.0`) may come in a later RFC as sugar over a guard.

### 3. Anchors

An **anchor** is a value whose storage other values depend on: an arena, a collected heap, a pool. A **dependent** is a value
valid only while that storage is: an arena box, a collected handle.

**A dependent borrows its anchor.** The anchor's operations that create dependents take it shared and return values that
carry the origin of that shared borrow:

```metel
extend Arena {
    fun alloc<T>(&self, value: T) -> Box<T, ArenaRef>;     // shared: allocating does not invalidate; borrows `self`
    fun reset(&var self);                                   // exclusive: invalidates every allocation
}
```

The rest is the ordinary borrow rule. `reset` and the arena's drop need exclusive access, which conflicts with every live
dependent's loan. An arena's dependents are ordinary boxes, `Box<T, A>` (RFC-0289 section 10.1): the allocator type
`ArenaRef<'a>` is zero-sized and carries the loan, so a box of an arena is one pointer and is written once for every
allocator. Dependents can be stored in other values, returned and passed around for as long as the loan lives, which
is what the earlier draft's `depends valid(@s)` expressed.

| The earlier draft | This RFC |
|---|---|
| storage identity `@s` | the origin of a shared borrow of the anchor |
| `struct ArenaBox<T, @s> depends valid(@s)` | `Box<T, ArenaRef<'a>>`, whose allocator holds a loan of the arena |
| `fun dispose<@s>(owner: StorageOwner<@s>) revokes @s` | `fun reset(&var self)`, or dropping the anchor |
| `NoOutstandingDependents(@s)` | no live loan conflicts with the exclusive borrow |
| a fresh-identity introduction, left open | not needed for plain anchors; brands where identity matters (section 4) |

**Epochs.** An arena that is reset while it stays alive gives each epoch its own borrow: `let e := arena.epoch();` borrows
the arena exclusively and allocates through `&e`; boxes of the epoch borrow `e`, and resetting happens when `e` is dropped,
after every box of the epoch. The earlier draft's per-object invalidation (slot reuse, generations) stays a library matter: a
key that is checked on each use holds no loan.

**Allocation that is not shared.** An anchor whose allocation can invalidate earlier allocations (a growable buffer that may
reallocate) cannot hand out dependents from `&self`; that is RFC-0143's "non-invalidating allocation" contract, and this
RFC relies on it.

### 4. Opened anchors: identity without a loan

An anchor can be shortened: a loan of arena `a` and a loan of arena `b` can be joined in one union, and a value can then
hold dependents of both. That is right for most anchors and wrong where the library needs to know which anchor a
dependent came from:

- a garbage-collected arena must know that an object holds handles of no other arena (RFC-0139 section 4);
- a branded cell or token (RFC-0076, RFC-0290) must only be opened by its own token;
- a key checked against one arena must not be looked up in another.

For these, the anchor's binding opens a fresh anchor (RFC-0291, RFC-0067 section 3), and its dependents carry it.
An opened anchor is an identity that cannot be unified with another, and it is **not a loan**: it holds no loans
(RFC-0067 section 3). Several of these dependents must not hold one:

| Dependent | Identity | Loan | Why |
|---|---|---|---|
| a token's cells (`Cell<'b, T>`) | yes | no | Opening a cell takes `&var token`; a loan per cell would conflict with it |
| a collected heap's root and stashed roots (`GcHeap<R>`, `Stashed<S>`) | no anchor in their type | no | They must survive `collect(&var self)`; a stashed root is re-instantiated at each block's anchor (RFC-0139 section 3) |
| a key checked against one arena | yes | no | The arena may be reset while keys exist; each use checks the key |
| a collected handle (`Gc<'g, T>`) | yes | no | Identity keeps edges in one heap; it exists only inside a mutation block, which borrows the heap exclusively and so excludes collection (RFC-0139 section 1) |
| a box of a branded arena | yes | yes | The identity in one anchor parameter, the loan of the arena in a second |

An opened anchor is written `'name` and named after its binding (RFC-0291). A dependent that needs both carries the
opened anchor for its identity and an ordinary anchor for its loan, which is a loan of the binding the anchor was opened
for (RFC-0067 section 5). Collection is the ordinary borrow rule: collecting needs exclusive access to the heap, and the
mutation block that handles are used in borrows it exclusively (RFC-0139). Identity and loan stay two things, written with
one kind of anchor: an opened anchor for identity, an ordinary one for a loan (RFC-0067 section 3).

### 5. What a trusted implementation must guarantee

A `Deref`, a guard or an anchor implemented with unsafe code (RFC-0026) is a trusted abstraction (RFC-0241 section 5.4).
Its obligation is the earlier draft's, for each reference it gives out and for that reference's whole lifetime:

```text
Alive(o, lifetime)   Located(o, p, lifetime)   Permit(o, mode, lifetime)
------------------------------------------------------------------------
                     give out a reference to o at p in mode
```

- **Alive:** the object is initialized, including every part the mode allows to be read or changed.
- **Located:** its address is usable and does not change (no reallocation, no moving collection) during the lifetime.
- **Permit:** no access that the mode excludes can happen during the lifetime: a lock is held, a borrow count is raised, or a
  loan of the anchor keeps the invalidating operations away.

The three must be about the same object: a raw pointer and three unrelated facts do not make a safe reference. For anchors,
the obligation is that every operation that can invalidate storage takes the anchor exclusively. These are proof
obligations of the library, stated in the formal model, not values the compiler tracks.

**A token's exclusive borrow must outlive what it gates.** A cell gated by a token (RFC-0076, RFC-0290) hands out an
exclusive reference only while the token is borrowed exclusively. The result must name both:

```metel
extend<'b, T> RcCell<'b, T> {
    fun borrow_mut(&self, token: &var RcToken<'b>) -> &var(self, token) T { .. }
}
```

Elided, the result would borrow from the receiver alone (RFC-0067 section 7, rule 3): the token's borrow would end at the
call, and two calls through one token would give two exclusive references to the same value. The signature is part of the
trusted obligation, and the compiler warns on the elided form (a receiver, another exclusive parameter and an exclusive
result with its anchor left out). Rust's `GhostCell` writes the same lifetime on both parameters for the same reason.

### 6. Where the rest of the earlier draft went

| Earlier draft | Now |
|---|---|
| access witnesses (acquire, project, reborrow, split, establish) as a compiler calculus | deferred (#2116). Projection, reborrowing and splitting stay the borrow rules of RFC-0122 and RFC-0067 |
| custodians and `depends valid(@s)` | loans of the anchor (section 3), or its brand (section 4) |
| `revokes @s` as an effect | exclusive access to the anchor; no effect needed |
| `&r` borrow regions | origins: RFC-0067 and RFC-0122 (Memory model settlement); RFC-0159 is superseded by RFC-0067 |
| `[T]` as an unsized payload, `&[T]` views | RFC-0124 and RFC-0172 (Storage contract) |
| arena boxes | `Box<T, A>` with the arena's allocator (RFC-0289 section 10.1), anchored as in section 3 |
| keys checked against an arena | RFC-0143's typed layers |
| `Rc` and branded cells | RFC-0074; shared mutation is RFC-0290, chosen by #2518 |
| tracing GC | RFC-0139 (garbage-collected arenas) |
| owning custody (a movable owner with handles into itself) | still open research (#2116) |

### 7. `&T` and `&var T` as language items (#2117)

| Option | What libraries can do | For | Against |
|---|---|---|---|
| **A. One primitive reference** (proposed) | Return `&T` and `&var T`, wrap them in guards, anchor with loans | One borrow checker; one reference type in Core | A library cannot define a reference with different rules (a counted or a relocatable reference) |
| **B. References are an aspect** that `&T` and library types implement | Define their own reference types through the aspect | Library references are first-class | Every reference rule becomes an aspect contract that a library implementation must uphold |
| **C. Access witnesses** (the earlier draft) | Build references from witnesses | Most general | A calculus no one has formalized; deferred by #2116 |

**Decided 2026-12-21 (language owner, #2117): option A.** RFC-0067 section 1 takes it: `&T` and `&var T` are the reference types, which std declares with lang keys
(RFC-0249) so that implementations such as `extend<T> &T: Copy` are written in std. That is a naming decision,
not a change to what a reference is. Section 1a gives library types the abilities option B was for, without moving the
borrow rules into aspect contracts. A does not block B later.

### 8. Under the first checker, B1

The first checker keeps references second-class (B1, RFC-0122 section 10): a reference is not returned, stored or
captured outside an explicit list. Until B2:

- `Deref` cannot be declared as above. Auto-dereference stays the compiler's special case for `Box` (RFC-0289) and for
  references, and libraries use closures (`rc.with(|v| ..)`, `with v := m.lock();` with RFC-0291).
- Guards are written as `with`-bodies: `fun lock<R>(&self, body: once fun(&var T) -> R) -> R`.
- Anchors use brands (section 4), and RFC-0139's collected heaps wait for B2: B1 checks the exclusive borrow of
  `mutate` against `collect`, but their API returns references (`m.root()`) and selects through handles, which B1 does
  not allow.

None of these is part of the target design. Each is replaced when origins arrive, and the replacement changes signatures,
which is a cost the first checker accepts. The forms hold at B1; the target design is B2 (RFC-0067 section 10, RFC-0122
section 10). Stage B0 was dropped on 2026-12-23.

### 9. In Metel-Core

Dereference and guards add nothing to Core: they are functions and values with origins. Anchors add nothing either; they
are loans. Opened anchors are the identity role of RFC-0159's region index, and a dependent with an identity and a loan
uses both roles. In the formal model, an anchor's invariant
holds its storage, a loan of it gives a fraction of that invariant, and exclusive access gives all of it back.

### 10. Order

1. Origins (RFC-0067, RFC-0122, RFC-0159), in Memory model settlement; #2117 is decided by RFC-0067.
2. `Deref`, `Index`, the aspects of section 1a and guards with this RFC; linear guards with RFC-0089.
3. Anchors with `Box<T, A>` (RFC-0289 section 10.1) and RFC-0143's allocators; brands as invariant origins with RFC-0291
   and RFC-0159.
4. Implementation follows the rewrite.

---

## Alternatives considered

### Handing out references

| Option | Shape | For | Against |
|---|---|---|---|
| **Returned references and guard values** (proposed; Rust's `Deref`, `MutexGuard`) | `fun deref(&self) -> &T`; a guard holds a reference and releases in its destructor | Familiar; guards are values that can be stored and passed | Needs origins; a non-linear guard can be leaked |
| **Lending functions** | `fun deref(&self) lend &T`: a function that takes the rest of the caller's extent as a call-once body, as RFC-0291's `with` | Release is guaranteed without linear types; works without origins | The extent is fixed by the caller's syntax; a lent reference cannot be returned or stored |
| **Accessor coroutines** (Swift's `_read` and `_modify`, Hylo's subscripts) | A yield-once coroutine lends a place and resumes after | Code runs after a mutation, which suits computed places (a setter that re-establishes an invariant) | A new run-time construct; overlaps guards |
| **Closures only** (`cell.with(|v| ..)`) | The library takes a closure | No language change | No auto-dereference; nesting |

Lending was this RFC's proposal while it was written against the former first stage, B0. With origins, a guard does everything a lent reference
does and can also be stored, and a linear guard gives the release guarantee where a leak would be unsound. Computed places
are guards too (section 2); what an accessor coroutine adds is field syntax, which can be sugar over a guard, so it is not
added (open question 3).

### Keeping storage valid

| Option | How | For | Against |
|---|---|---|---|
| **Loans of the anchor** (proposed) | Dependents hold the origin of a shared borrow of the anchor | No new rule; the borrow checker does it | An anchor cannot move while dependents exist |
| **Opened anchors** (proposed where identity matters) | Dependents carry the anchor opened at its binding, and an ordinary loan of it in a second anchor when they must also keep it valid | Tells anchors apart; keeps edges within one anchor | A dependent cannot leave the scope where the brand was opened, except packed with its anchor |
| **Storage identities** (`@s`, the earlier draft) | A separate kind of identity parameter with validity effects | Precise | Refused (#2116): a third identity kind beside origins and brands |
| **Checks at run time** (generational references in Vale, slot generations) | Each access checks that the storage is still the same | No static restriction | A cost on every access; an error is found when the program runs |

---

## Prior art

- **Rust**: `Deref`, guards, the leak problem and `mem::forget`; `bumpalo` and `typed-arena` (arena boxes tied to a borrow
  of the arena); `GhostCell` and `qcell` (brands for access); `gc-arena` (branded handles).
- **Swift** `_read` and `_modify` accessors; **Hylo** subscripts that yield a place.
- **Vale**: generational references, the run-time alternative.
- **Project Verona**: regions as the anchors of the objects inside them.

---

## Interactions

- **RFC-0067.** Anchor syntax and elision, the reference types, opened anchors, and the decision on #2117 (section 7).
- **RFC-0122, RFC-0159.** Origins, returned and stored references; brands as a region-index role.
- **RFC-0139.** Garbage-collected heaps: handles carry the heap's opened anchor, `Gc<'g, T>`, and are used inside a
  mutation block that holds a loan of the heap.
- **RFC-0143.** Raw storage and typed layers; non-invalidating allocation.
- **RFC-0289.** `Box` keeps its place rules for moving out; its dereference is a `Deref`. `Box<T, A>` is an arena's
  dependent (section 3).
- **RFC-0110.** Selector auto-dereference goes through `Deref`.
- **RFC-0089.** Linear guards.
- **RFC-0291.** Brands opened at a binding; `with` for the B1 forms of section 8.
- **RFC-0281, RFC-0290 (#2518).** Cells hand out their content through guards or closures.
- **RFC-0074.** `Rc` dereferences through `Deref`.
- **RFC-0274.** Existentials and closures carry the origins and brands they hide.
- **RFC-0249.** The reference types are declared in std with lang keys (section 7).
- **RFC-0026.** Trusted implementations are written with unsafe code.
- **#2439.** `List::get` and iteration return references.

---

## Open questions

None blocks acceptance; each names where it is settled.

1. ~~**Linear guards by default.**~~ Decided 2026-12-22 (language owner): std's guards are `Discard`, and `discard(g)`
   releases early; a guard is linear only where a leak would be unsound, such as a scope that joins borrowing fibers
   (section 2). Every std guard linear was the alternative.
2. **Moving an anchor.** A borrowed anchor cannot move. An arena that should move with its boxes inside (a `Box`ed arena,
   whose storage is stable) needs a way to say that its loans survive a move of the handle. Folded 2026-12-22 (language
   owner) into RFC-0067 question 7, self-referential values: a borrowed anchor cannot move until then, and a library may
   bundle an owner with its dependents as a trusted type (section 5).
3. ~~**Accessors for computed places.**~~ Decided 2026-12-22 (language owner): computed places are guards, and no
   yield-once accessor is added (section 2). Field syntax over a guard may come in a later RFC.
4. ~~**Brand or origin for arenas.**~~ Decided 2026-12-22 (language owner): two types. `Arena` holds loans only, so boxes
   of several arenas mix; a separate `BrandedArena<'b>` carries a brand as well, with one `alloc` each (RFC-0076's arena
   example). The branded type's design and timing belong with the arena types (RFC-0143). One type with two allocation
   methods, and branded arenas whose brand a conversion forgets, were the alternatives; the second may be revisited.
5. ~~**The signatures of section 1a.**~~ Decided 2026-12-22 (language owner): `Reborrow` and `CoerceShared` are markers
   the compiler checks, and projection is a `map` method per type (section 1a). A generic `Project` aspect waits on
   labels and generic associated types. Written aspect methods, which need aspects over a type with its anchor left
   out, were the alternative. At B1 guards are `with`-bodies (section 8), which need none of them.

---

## Decision

**Outcome:** Accepted 2026-12-22 (language owner) for v0.18.0, Memory model settlement. The open questions are decided or
assigned in the text; integration into the spec is the next step.
