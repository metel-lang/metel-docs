---
id: rfc-0242
title: "Library-Defined References: Lending and Anchors"
date: '2026-11-17'
updated: '2026-12-15'
status: draft
bucket: extended
---

## Summary

Libraries that manage storage (`Box`, `Rc`, `Gc`, cells, `Mutex`, arenas, the elements of a list) need two things from the
language that it does not give them under B0, where a reference is never returned or stored:

1. **Lending.** Give the caller a reference to a place the library manages, for a bounded extent, and run code when the
   extent ends (release a lock, end a borrow count, unpin).
2. **Anchoring.** Keep storage valid while values that depend on it are live, and invalidate it (free, reset, collect) only
   when none are.

This RFC proposes one mechanism for each, both built on designs that came after its first draft:

- **Lending functions.** A function declared `lend &T` gives its caller a reference once and resumes when the caller is
  done with it. It is a function whose last parameter is the rest of the caller's extent, as RFC-0291's `with` is, so it
  needs no new run-time machinery. `Deref` is a lending function, so auto-dereference through `Box`, `Rc`, `Gc` and guards
  works under B0.
- **Brand anchors.** A type whose storage other values depend on is created with a fresh brand opened at its binding
  (RFC-0291). Its dependents mention the brand. An operation that invalidates the storage takes the anchor exclusively, and
  at every call that passes such access, no other argument and no value live after the call may depend on the brand.

```metel
fun print_all(m: &Mutex<List<String>>) {
    for (let s in m.lock()) { println(s); }        // the lock is held for the `for` statement, then released
}

fun build() -> i64 {
    let arena := Arena::new();                     // Arena<'arena>
    var first := arena.alloc(10);                  // ArenaBox<'arena, i64>
    var second := arena.alloc(20);
    let a := &var *first;                          // lent by ArenaBox's `deref_var`; borrows `first`, not the arena
    let b := &var *second;                         // fine: a second owner, a second borrow
    *a += 1;
    *a + *b
}                                                   // boxes drop first, then the arena: no box is live when it is freed
```

`&T` and `&var T` remain the only reference types. A library does not define new kinds of reference; it lends the
existing ones and anchors the storage behind them.

This replaces the draft of 2026-11-18, which proposed compiler-tracked access witnesses, first-class custodians, storage
identities `@s` with `depends valid(@s)`, and a `revokes @s` effect. The language owner dropped `@s` on 2026-11-20
(metel-core#2116), which also asked for the universal access witness to be deferred. Section 6 says where each part of the
earlier draft went. All syntax is illustrative. Nothing here is accepted or implemented.

---

## Motivation

### Under B0, a library cannot hand out a reference

B0 (#1349) keeps references second-class: a reference is a parameter or a block-scoped local, and returning one moves it
out of what B0 can check (`spec.ownership.references-and-moves`; returned borrows wait on origins, #2439). That rules out
the usual shape of a smart pointer:

```metel
extend<T> Rc<T> {
    fun deref(&self) -> &T { .. }     // returns a reference derived from `self`: needs returned borrows
}

extend<T> Mutex<T> {
    fun lock(&self) -> Guard<T> { .. }    // Guard stores a reference to the mutex: needs stored references
}
```

So today every library type that holds a value behind a pointer needs special treatment by the compiler (`Box`'s
dereference in RFC-0289 section 2, list indexing) or a closure (`cell.with(|v| ..)`). Neither scales to user libraries.

### A handle needs its storage to stay valid

An arena box, a collected handle and an arena key all depend on storage that someone else owns. The earlier draft named
the storage `@s` and checked a `revokes @s` effect. Brands, which Metel needs anyway for tokens, cells and `Rc`
(RFC-0076, RFC-0290), give the same information once a brand can be opened by a binding (RFC-0291): the type of a dependent
names the anchor's brand.

### What the earlier draft got right

Its abstract-machine statement stays the obligation of every trusted implementation (section 5): a safe reference to an
object needs, for its whole extent, that the object is **alive**, that its **location** is usable and stable, and that the
access is **permitted** by an authority that no overlapping access contradicts. This RFC keeps that obligation and drops the
proposal to make each part a first-class value checked by the compiler.

---

## Proposal

### 1. Lending functions

```metel
aspect Deref {
    type Target;
    fun deref(&self) lend &Self::Target;
}

aspect DerefVar: Deref {
    fun deref_var(&var self) lend &var Self::Target;
}

extend<T> Mutex<T> {
    fun lock(&self) lend &var T {
        self.raw.acquire();
        lend unsafe { &var *self.data.as_ptr() };     // RFC-0026; section 5 states what this must guarantee
        self.raw.release();
    }
}
```

**Meaning.** `fun f(params) lend R { before; lend e; after }` is a function with one more parameter, the **body**, a
call-once function (RFC-0232) that receives the lent value:

```metel
fun f<X>(params, body: once fun(R) -> X) -> X { before; let x := body(e); after; x }
```

A call of a lending function passes the rest of the caller's **extent** as the body (section 2). This is RFC-0291's `with`,
applied by the compiler instead of written, so its rules carry over: `return`, `break`, `continue` and `?` inside the extent
leave through the lending function's normal return and its `after` part runs (RFC-0291 section 5), and the lending function
cannot see or change what the extent produces (RFC-0291 section 4, rule 4).

**Rules.**

1. Every path through the body of a lending function reaches exactly one `lend`, or diverges (a panic, an endless loop).
2. The lent reference's origin is the lending function's reference parameters, as if it were a borrow of them: lending
   from `&self` keeps `self` borrowed for the extent, lending from `&var self` keeps it exclusively borrowed.
3. The lent reference is B0's: it is a block-scoped reference local of the caller (#1361) or a temporary, never stored or
   returned. So lending needs no origins.
4. A panic inside the extent runs the `after` part while unwinding (RFC-0283), as a destructor would.
5. An effect handler that could resume a continuation more than once cannot capture an extent: the body is `once`. With
   effects (RFC-0140, RFC-0245) this is a check on the handler's operation kind.

### 2. Extents

The extent of a lent reference is the extent a guard value would have in its place:

| Use | Extent | Example |
|---|---|---|
| a temporary in an expression | the enclosing statement | `m.lock().push(4);` |
| the iterated expression of `for` | the `for` statement | `for (let s in m.lock()) { .. }` |
| the initializer of a reference local | the rest of the block | `let items := m.lock();` |
| `with` | the rest of the block, written | `with items := m.lock();` |

The end of an extent is a fixed point in the program, not the last use of the reference, because releasing a lock or a
borrow count is observable. A `let`-bound lent reference holds its lender until the end of the block; a shorter extent is
written with a block or with the temporary form.

### 3. Auto-dereference through lenders

RFC-0110's selector auto-dereference and RFC-0289 section 2's places through a box become one rule: when a selector or
method call needs a place of type `T` and the receiver has a type with `Deref<Target = T>`, the compiler calls `deref`
(or `deref_var` for an exclusive use) and the extent is the enclosing statement. So `rc.value`, `gc.next.get()`,
`b.field = 3` and `guard.push(4)` need no special case for any of these types. `Box`'s place rules (moving out through
`*b`, partial moves) stay with RFC-0289, since a box owns its value and a lender does not.

Indexing (`list[i]`) is a lending function of `Index` in the same way, which gives `List::get` a reference without copying
the element (#2439).

### 4. Brand anchors

**Anchors and dependents.** An **anchor** is a value whose storage other values depend on. It is made with a fresh brand
opened at its binding (RFC-0291 section 2), and std declares which of its operations invalidate that storage. A type
**depends on** the brand `'a` when a value of it can hold something that is valid only while the anchor's storage is. It is
computed from the type's contents, as RFC-0139 section 2 computes "exposes":

- the dependent types the anchor's library declares (`ArenaBox<'a, T>`, `Gc<'g, T>`) depend on the brand;
- a reference whose origin includes such a value depends on it;
- a struct, enum, record, tuple or array depends on it when a field does; a type parameter, an existential or a closure when
  what it hides may (RFC-0274, RFC-0291);
- the anchor itself does not, nor do types the library declares independent (`Root<'g, T>`, an `ArenaKey<'a>` that is
  checked when it is used).

**The anchor rule.** An operation that invalidates the storage of `'a` takes the anchor exclusively: `&var` of it, or the
anchor by value (its drop). A call **passes exclusive access** to the anchor when an argument is `&var` of, or owns, a value
that contains the anchor. At such a call:

1. no other argument may depend on `'a`, and
2. no value live after the call may depend on `'a`, counting values whose destructor will still run.

Only functions that receive exclusive access can invalidate, so the rule holds by induction over the call stack. An
operation that only adds storage (allocating in an arena) takes the anchor shared and is not restricted.

| The earlier draft | This RFC |
|---|---|
| storage identity `@s` | the brand of the anchor, opened at its binding |
| `struct ArenaBox<T, @s> depends valid(@s)` | `struct ArenaBox<brand 'a, T>`, declared dependent on `'a` |
| `fun dispose<@s>(owner: StorageOwner<@s>) revokes @s` | `fun reset(&var self)` on the anchor, checked by the anchor rule at each call |
| `NoOutstandingDependents(@s)` | rule 2, over liveness and types |
| a fresh-identity introduction, left open | RFC-0291's opening at `let` |

**Epochs.** An arena that is reset while it stays alive gives each epoch a brand of its own, with `with` (RFC-0291
section 4):

```metel
fun frame(arena: &var Arena<'arena>) {
    with e := arena.epoch();                        // Epoch<'e>; boxes allocated through `e` depend on 'e
    let scratch := e.alloc(List::new());
    ..
}                                                   // the body returns, no 'e value survives it, and the epoch is reset
```

The earlier draft's per-object invalidation (slot reuse, generations) stays a library matter: a key that is checked on
each use does not depend on the anchor and is not restricted.

**Collection is an instance.** RFC-0139's collection rule is the anchor rule for a garbage-collected arena, where
invalidation reclaims only unreachable values and `Root<'g, T>` is the declared independent type.

### 5. What a trusted lender or anchor must guarantee

A lending function or an anchor implemented with unsafe code (RFC-0026) is a trusted abstraction (RFC-0241 section 5.4).
Its obligation is the earlier draft's, for each lent reference and for its whole extent:

```text
Alive(o, extent)   Located(o, p, extent)   Permit(o, mode, extent)
------------------------------------------------------------------
                  lend a reference to o at p in mode
```

- **Alive:** the object is initialized, including every part the mode allows to be read or changed.
- **Located:** its address is usable and does not change (no reallocation, no moving collection) during the extent.
- **Permit:** no other access that the mode excludes can happen during the extent: a lock is held, a borrow count is
  raised, or the anchor rule keeps the invalidating operations away.

The three must be about the same object: a raw pointer and three unrelated facts do not make a safe reference. For
anchors, the obligation is that every operation that can invalidate storage takes the anchor exclusively; the anchor rule
then keeps dependents from outliving it. These are proof obligations of the library, stated in the formal model, not
values the compiler tracks.

### 6. Where the rest of the earlier draft went

| Earlier draft | Now |
|---|---|
| access witnesses (acquire, project, reborrow, split, establish) as a compiler calculus | deferred (#2116). Lending covers acquisition with cleanup; projection, reborrowing and splitting stay the borrow rules of RFC-0122 and RFC-0067 |
| custodians and `depends valid(@s)` | brand anchors (section 4) |
| `revokes @s` as an effect | the anchor rule; no effect needed |
| `&r` borrow regions | origins: RFC-0067, RFC-0122, RFC-0159 (Memory model settlement) |
| `[T]` as an unsized payload, `&[T]` views | RFC-0124 and RFC-0172 (Storage contract) |
| arena boxes and keys | RFC-0143's typed layers, with brands from RFC-0291 and anchors from here |
| `Rc` and branded cells | RFC-0074; shared mutation is RFC-0281 or RFC-0290 (#2518) |
| tracing GC | RFC-0139 (garbage-collected arenas) |
| owning custody (a movable owner with handles into itself) | still open research (#2116) |

### 7. `&T` and `&var T` as language items (#2117)

| Option | What libraries can do | For | Against |
|---|---|---|---|
| **A. One primitive reference; libraries lend it** (proposed) | Lend `&T` and `&var T` from places they manage | One borrow checker; one reference type in Core; works under B0 | A library cannot define a reference with different rules (a counted or a relocatable reference) |
| **B. `&T` elaborates to a std `Ref<T>`** | Define their own reference types through an aspect | Library references are first-class | Every reference rule becomes an aspect contract; needs origins and stored references first |
| **C. Access witnesses** (the earlier draft) | Build references from witnesses | Most general | A calculus no one has formalized; deferred by #2116 |

With A, std still names `&T` and `&var T` as language items (RFC-0249) so that aspect implementations such as
`extend<T> &T: Copy` are written in std; that is a naming decision, not a change to what a reference is. Option B stays
possible after origins exist, and A does not block it. #2117 is decided in Memory model settlement.

### 8. In Metel-Core

A lending function is a Core function with a continuation parameter, so lending adds no Core construct; the extent
becomes a call. The anchor rule is a typing check over liveness. In the formal model a brand is a ghost name, an anchor
holds the full authority of its brand, and a dependent holds a fraction; the anchor rule makes exclusive access to the
anchor imply that no fraction is outstanding.

### 9. Order

1. Brand existentials and `with` (RFC-0291).
2. Lending functions and the `Deref` aspect, decided with #2117 in Memory model settlement.
3. The anchor rule, reviewed with RFC-0139 and with RFC-0143's typed layers.
4. Implementation follows the rewrite.

---

## Alternatives considered

### Handing out references

| Option | Shape | For | Against |
|---|---|---|---|
| **Lending functions** (proposed) | `fun deref(&self) lend &T`, a function that takes the rest of the extent | Works under B0; guards without stored references; cleanup is ordinary code | The extent is fixed by the caller's syntax; a lent reference cannot be returned |
| **Returned references and guard values** (Rust's `Deref`, `MutexGuard`) | `fun deref(&self) -> &T`; a guard stores a reference and releases in its destructor | Familiar; extents end at a guard's drop | Needs returned and stored references (origins, B1); a guard can be leaked, so release is not guaranteed |
| **Accessor coroutines** (Swift's `_read` and `_modify`, Hylo's subscripts) | A yield-once coroutine lends a place | The same idea as lending, proven in two languages | A coroutine is a new run-time construct; lending gets the same from a continuation parameter |
| **Closures only** (`cell.with(|v| ..)`) | The library takes a closure | No language change | No auto-dereference; nesting; not usable in place expressions |

Lending is the accessor coroutine of Swift and Hylo expressed with RFC-0291's body parameter. A compiler is free to
implement it as a coroutine split into the parts before and after `lend`.

### Keeping storage valid

| Option | How | For | Against |
|---|---|---|---|
| **Brand anchors** (proposed) | Dependents mention the anchor's brand; invalidation takes the anchor exclusively | No new kind of parameter; uses brands that exist for other reasons; checked statically | A dependent cannot leave the block where the anchor was opened, except packed in a brand existential with its anchor |
| **Origins on handles** (Rust's `ArenaBox<'a, T>` holding `&'a Arena`) | A handle stores a reference to the arena | Familiar | Stored references (B1); arena reset needs exclusive borrow of something every box borrows |
| **Storage identities** (`@s`, the earlier draft) | A separate kind of identity parameter with validity effects | Precise | Refused (#2116): a third identity kind beside lifetimes and brands |
| **Checks at run time** (generational references in Vale, slot generations) | Each access checks that the storage is still the same | No static restriction | A cost on every access; an error is found when the program runs |

---

## Prior art

- **Swift** `_read` and `_modify` accessors and yield-once coroutines.
- **Hylo** (formerly Val): mutable value semantics, subscripts that yield a place, no first-class references.
- **Kotlin** inline lambdas and **Ruby** blocks: non-local exits from a body passed to a function (RFC-0291 section 5).
- **Rust**: `Deref`, guards, `GhostCell` and `qcell` (brands for access), `bumpalo` and `typed-arena` (arena boxes tied by
  lifetime), `gc-arena` (branded handles).
- **Vale**: generational references, the run-time alternative.
- **Project Verona**: regions as the anchors of the objects inside them.

---

## Interactions

- **RFC-0291.** Brand existentials and `with`; lending is `with` applied by the compiler.
- **RFC-0139.** Garbage-collected arenas: the anchor rule's instance for collection.
- **RFC-0143.** Raw storage and typed layers: arenas and their boxes are anchors and dependents.
- **RFC-0289.** `Box` keeps its own place rules for moving out; its dereference is a `Deref`.
- **RFC-0110.** Selector auto-dereference goes through `Deref` (section 3).
- **RFC-0122, RFC-0067, RFC-0159.** Origins. A lent reference's origin is its lender's reference parameters.
- **RFC-0281, RFC-0290 (#2518).** Cells lend their content (`RefCell::borrow`, or RFC-0290's `with`).
- **RFC-0074.** `Rc` dereferences through `Deref`.
- **RFC-0274.** Existentials and closures must show the brands they hide.
- **RFC-0283.** The `after` part of a lender runs during unwinding.
- **RFC-0140, RFC-0245.** A multi-shot handler cannot capture an extent.
- **RFC-0249, #2117.** `&T` and `&var T` as language items (section 7).
- **RFC-0026.** Trusted lenders are written with unsafe code.
- **#2439.** `List::get` and iteration lend instead of copying.

---

## Open questions

1. **Spelling.** `lend` as the keyword in the signature and the statement, or `yield` as Swift and Hylo write it.
2. **Extent of a `let`-bound lent reference.** The rest of the block (proposed), or the last use, which is shorter but makes
   the release point depend on code further down.
3. **Lending from a lent reference.** `m.lock().items[i]` lends through two lenders; the extents nest, and the inner one
   ends first. Whether the compiler must flatten this or can keep it as nested bodies is a matter for the implementation.
4. **Returning a lent reference once origins exist.** Whether a function can lend onward what it was lent (`fun first(&self)
   lend &T { lend self.items.get(0) }`, which is already a lend inside a lend), and whether returning ever replaces lending.
5. **Library-declared dependence.** How a library says that `ArenaBox<'a, T>` depends on `'a` and `ArenaKey<'a>` does not:
   an attribute on the brand parameter, or a marker aspect.
6. **Moving an anchor.** A moved arena keeps its brand, and its dependents stay valid only if its storage does not move with
   it. The anchor's library states whether its storage is stable under a move; a `Box`ed arena is the safe default.

---

## Decision

**Outcome:** *(pending)*
