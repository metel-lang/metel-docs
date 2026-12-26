---
id: rfc-0308
title: "Self-Referential Values and the Move Aspect"
date: '2026-12-26'
status: draft
bucket: core
tracking: 'https://github.com/metel-lang/metel-core/issues/2592'
---

> **Draft (2026-12-26).** Owns RFC-0067 open question 7 ("Interior references"), which absorbed its question 5 and
> RFC-0242 question 2, and the part of owning custody (metel-core#2116) that concerns an owner held together with
> borrows of it. Written after a survey of the corpus found no RFC that proposes rules for either. Nothing here is
> accepted or implemented. Syntax not already in the spec is illustrative.

## Summary

A field may borrow from another field of the same value: `struct Parser { arena: Arena, nodes: List<&(self.arena)
Node> }`. The anchor `self.arena` is **relative**: it names a field of whichever value holds it, so moving a `Parser`
from `p` to `q` turns the loan of `p.arena` into a loan of `q.arena`. Whether the move is sound depends on where the
borrowed data lives:

- When the owner field's target is heap storage that does not move (a `Box`, an arena's chunks, a frozen `List` buffer),
  the move copies only the owner's pointer, and the struct moves freely.
- When the dependents borrow the owner field inline, the struct **does not implement `Move`**, a new default aspect: it
  is built in its final place and never moved.

`Move` is the second default aspect after `Sized` (RFC-0172 section 2b). Every type implements it unless a field does
not, it holds an inline self-loan, or it opts out (`extend Node: !Move;`), and generic code accepts immovable values
with `T: ~Move`. It also serves foreign types that must not move and values whose address is registered elsewhere.

Owner fields are frozen while the value lives, a literal may build a dependent from an owner initialized earlier in
the same literal, dependents are dropped before their owners, and a value with a self-loan is not `Copy`.

---

## Motivation

1. **The spec has a hole.** The anchor grammar accepts `&(self.buf) T` in a field type (`AnchorPlace → ( IDENTIFIER
   | "self" ) ..`, `spec.types.anchors`), and no rule says what it means or rejects it. A field's anchor is otherwise a
   parameter of the struct, `struct Holder<'a> { r: &('a) i64 }`, or nothing (elision rule 5).
2. **The common case has no checked form.** A parser that owns its arena and the nodes allocated in it, a buffer and
   the tokens that slice it, a decoded document and the views into it: each needs an owner held together with
   borrows of it. Today the borrowed value cannot move (`spec.ownership.borrow-checking` conflicts, `T0020`), so the
   owner must stay in a local of the caller, or the dependents become indices, or a library hand-writes a trusted
   bundle under RFC-0242 section 5. RFC-0143 section 10 calls this case a blocking prerequisite and sketched a capsule on
   the refused `@s` model.
3. **Two homes, no owner.** RFC-0067 question 7 defers to "a later RFC on self-referential values"; RFC-0242 section 6
   and RFC-0289 section 9 defer to owning custody (metel-core#2116). Neither proposes rules.
4. **Some values must not move.** A foreign type whose address C code keeps (RFC-0027), an intrusive list node, a
   buffer that the operating system is still writing into, and a value whose fields borrow each other inline all need a
   type that cannot be moved. Every type moves by copying its bytes today, which RFC-0289 relies on.
5. **Metel does not need `Pin` for the reason Rust did.** Rust's `Pin` exists mainly because an `async fn` becomes a
   value that holds its locals and borrows of them and is moved before it runs. Metel's fibers (RFC-0003) and
   continuations (RFC-0140) keep frames on the heap, and moving the handle does not move the frame. What remains is data,
   and a type that cannot move.

---

## 1. The `Move` aspect

**1a. A default aspect.** std declares `@lang::move aspect Move { }` in `std::lang`. It is a default aspect under
RFC-0172 section 2b: implied for every type parameter, associated type and existential hidden type, and suppressed with
`~Move`. An aspect's `Self` starts without it, as without `Sized`.

**1b. Which types implement it.** The compiler implements `Move` for every type except:

- a struct, enum, tuple, record or array that holds by value a field or element whose type does not implement it;
- a type with an inline self-loan (section 3);
- a type that opts out with a negative implementation, `extend Node: !Move;`, written beside its declaration;
- a type parameter or hidden type bounded `~Move`, where it is not known.

No program writes a positive implementation. Unlike `Sized`, whose implementation follows from layout alone, `Move`
may be given up by a declaration; RFC-0172 section 2b's rule that no program writes an implementation of a default
aspect is amended for `Move`'s negative implementation.

**1c. What moving is.** A move copies a value's bytes to a new place and ends the old one: a by-value assignment, an
argument, a return of a named value, a capture by value, a move out of a place, and a swap or replacement of a whole
value. Each needs `Move`. A value of a type without it is created in its final place (section 5) and stays there until
it is dropped.

**1d. What a value without `Move` can do.** It can be borrowed, shared and exclusively, and its fields can be changed in
place through `&var`. It can be handed over without moving through an owning reference, `&own(a) T` (RFC-0301), which
passes ownership and lends the storage. It can live in a `Box`, which never moves its target (RFC-0289 section 9), and
`Box<T>` declares `T: ~Move`. It cannot be `Copy`, since a copy is a move that keeps the source, and a whole assignment
`*p = v` of a named value is a move, while `*p = Node { .. }` builds in place (section 5).

**1e. Generic code.** A body with `T: ~Move` may borrow a `T`, pass `&T`, `&var T` and `&own T`, and drop one it owns;
it may not move one. A container that moves its elements requires `Move`: `List<T>` reallocates and keeps the implied
bound. `Option<T>` holds `T` inline, so an `Option` of an immovable `T` is immovable; its methods that move the payload
out (`take`, `unwrap`) require `T: Move`. std's types adopt `~Move` one at a time, as Swift's adopted `~Copyable`.

**1f. Timing.** `Move` ships with the first types that lack it, which this RFC introduces (RFC-0172 section 2b): no
existing program uses an immovable type, so implying `Move` everywhere breaks none.

## 2. Relative anchors

**2a. Syntax.** In the type of a field of a struct, or of an enum variant, an anchor may name another field of the same
value as `self.f`, with RFC-0067's anchor list syntax and statically named field paths:

```metel
struct Parser {
    arena: Arena,
    nodes: List<&(self.arena) Node>,
}

struct Tokens {
    text: String,
    words: List<&(self.text) str>,
}
```

`self` alone, a loan of the whole value including the field that holds it, is an error. An enum variant's field may
name only a field of the same variant. The named field is the **owner**, and the field that names it a **dependent**.
The owner is declared before its dependents, and the relation is acyclic; chains are allowed (`c` borrows `b`, which
borrows `a`).

**2b. Meaning.** A relative anchor is a loan held by the value itself. For a value at place `s`, the dependent `s.f`
has the anchor `'(s.owner)`. When the value moves from `p` to `q`, its relative loans move with it and become loans of
`q.owner`; this is the rule RFC-0067 question 5 asked for, that the loans travel with the value. A struct's type has
no anchor parameter for its relative anchors, so a `Parser` can be returned, stored and moved like any value of a type
without anchors.

**2c. Reading a dependent.** A dependent read through a borrow of the value carries that borrow: through `p: &Parser`,
`(*p).nodes` holds references with the anchor `'((*p).arena)`, which lives within `p`'s anchor. A method
`fun first(&self) -> &Node` returns a reference that elision ties to `self`, as any method's.

## 3. The owner's layout decides moves

**3a. Stable targets.** std declares a marker aspect, `@lang::stable_target aspect StableTarget requires OwnsTarget`.
A type implements it when its target (RFC-0289 section 2a) is storage that does not move when the value moves, and
does not move or shrink while the value is borrowed shared: `Box<T>`, `String`, `List<T>` (a shared borrow forbids the
growth that would reallocate) and std's arenas, whose chunks never move. As with `OwnsTarget`, only std implements it
(`T0045` elsewhere): the compiler cannot check the promise. Rust's ecosystem states the same promise as `StableDeref`.

**3b. Borrowing through a stable owner.** When the owner's type implements `StableTarget`, a reference with the anchor
`self.owner` may borrow only places under its target, `*self.owner`, never the owner field itself. Moving the value
copies the owner's pointer and leaves its target in place, so every dependent stays valid, and the value implements
`Move` if its other fields do. `Parser` and `Tokens` above are movable.

**3c. Inline owners.** When the owner's type does not implement `StableTarget`, the dependents borrow the owner field
in place:

```metel
struct Frame {
    buf: [u8; 256],
    head: &(self.buf) [u8],
}
```

A move would leave `head` pointing at the old `buf`, so `Frame` does not implement `Move` (section 1b). It is built in
place and used where it is, through a `Box<Frame>` or a local that is never moved.

## 4. Owners are frozen

From the end of a value's construction to the start of its drop, each owner field is under the value's own loan:

- **Shared** (`&(self.owner)`): the owner may be read through shared paths. It may not be borrowed `&var`, assigned,
  moved out or dropped early, and `&var self` methods may change every other field.
- **Exclusive** (`&var(self.owner)`): the owner is not reachable by its path at all, only through its dependents, since
  a holder of `&var self` would otherwise have two writable paths to it.

A dependent may be assigned a new borrow of its owner, `self.words.push(&self.text[0..3])`, since the borrow is taken
under the value's own shared loan. Moving a dependent out, `let ws := s.words`, carries its loan of `s.text` to the new
holder: `s` is partially moved, and `s.text` stays frozen while `ws` lives (RFC-0137). The owner cannot be moved out
while a dependent that names it is initialized.

## 5. Construction

**5a. Two phases in one literal.** A literal may initialize a dependent from an owner initialized earlier in the same
literal, which it names `.owner`:

```metel
let p := Parser { arena := Arena::new(), nodes := parse(&.arena, source) };
let t := Tokens { text := read_file(path)?, words := split_words(&.text) };
```

The owner is in the literal's storage when the dependent's initializer runs, and the dependent's anchor is `self.owner`
from then on. A dependent initialized from anything else is checked as an ordinary borrow, and borrowing a value
outside the literal under a relative anchor is an error.

**5b. Result locations.** A value is built directly in its **result location**, without a move, when the literal or
call that makes it is the initializer of a `let`, the operand of a `return` or the result of a function or closure
body: the callee's result is built in the caller's place. Zig's result locations and C++17's guaranteed copy elision
are the precedent. A value without `Move` can be made only in such a position, or in a std operation that builds into
storage, such as `Box::emplace(|| Frame { .. })`, whose closure's result is built in the box.

A stable-owner value such as `Parser` implements `Move`, so its literal may also be built anywhere and moved. A value
with an inline owner, such as `Frame`, may not.

## 6. Drop, copies and clones

- **Drop order.** A dependent is dropped before every owner it names; the order of other fields is unchanged. A
  `Deinit` of the value itself runs first, with every field alive.
- **No `Copy`.** A type with a relative anchor is not `Copy`: the copy's dependents would borrow the source's owner.
- **Clones are written.** `derives Clone` is an error for such a type; a written `clone` builds a new owner and new
  dependents, as Rust's `ouroboros` and `self_cell` require of their users.

## 7. Suspended computations and other users

- **Continuations and fibers.** A captured frame that holds a local and a borrow of it is a value with an inline
  self-loan, and so without `Move`. It lives on the heap and the continuation or fiber handle points to it, as a `Box`
  points to a `Frame`, so moving the handle is allowed and no `Pin` is needed (RFC-0140, RFC-0003).
- **Foreign types.** A C type whose address C code keeps is declared `extend CType: !Move;` and used through a pointer
  (RFC-0027).
- **Registered addresses.** An intrusive list node, or a buffer lent to the operating system, opts out of `Move` the
  same way.
- **Not covered.** A lazy whose thunk refers to the lazy's own value (RFC-0199), parent pointers in a tree and other
  graphs, which keep using `Rc` (RFC-0074), GC arenas (RFC-0139) or indices.

---

## Alternatives Considered

**Workarounds only.** Indices, checked keys, arenas kept in a caller's local, and `Rc` cover many cases today
(RFC-0242 sections 3 and 4). The owner-with-dependents case stays a trusted library bundle per type, with no check.

**`Pin` and an `Unpin` auto aspect (Rust).** A pointer wrapper promises that its target does not move, and `Unpin`
marks types for which the promise is empty. It covers everything, but projections through a pin need unsafe code or
macros, and the property belongs to the type, not to each pointer. Rust chose it because adding `?Move` after 1.0
would have changed every generic declaration; Metel can add `Move` now (section 1f).

**Move constructors or move hooks (C++, Mojo's `__moveinit__`).** A move runs code that fixes interior pointers. Moves
stop being byte copies, which RFC-0289's representation and every generic container rely on, and a move can fail or
panic. Mojo also lets a type have no move constructor at all, which is this RFC's `!Move`.

**Relative pointers (offsets, Cap'n Proto, rkyv).** An interior reference stored as an offset survives any byte copy,
so an inline self-referential value stays movable. It is a different pointer type with its own rules for every
operation, and is better as an unsafe library type (RFC-0026) than as a language rule.

**A `'self` anchor without stable targets.** Earlier Rust proposals gave fields a `'self` lifetime. Without section 3's
split, either every self-referential type is immovable or a move silently breaks inline references.

**A library only (`ouroboros`, `self_cell`, `yoke`).** These crates build the owner and dependents with closures and
check them through higher-ranked lifetimes and unsafe code. Metel has neither unsafe code nor a stable-target promise
yet, and the rules here are what such a library would need to have checked.

---

## Open Questions

1. **The spelling of an earlier field in a literal.** `.arena` (section 5a) reads like RFC-0123's field selection in
   rows. Alternatives: naming the field bare (`&arena`), which collides with locals, or `self.arena`, which is the
   receiver in a method.
2. **Opting out of `Move`.** A negative implementation (section 1b) or a class keyword beside `copy` and `linear`
   (`immovable struct Node`). The keyword reads well at the declaration; the implementation reuses an existing form.
3. **Which std types implement `StableTarget`.** `Box`, `String`, `List` and arenas are proposed. `Rc` keeps its target
   in place, but a borrow of `*rc` is already a shared loan of a value other holders may also reach. `List` relies on a
   shared loan forbidding growth.
4. **By-value `Self` methods.** A method that takes or returns `Self` by value needs `Self: Move` as well as `Sized`;
   RFC-0172 section 2d's sized-only methods would become "methods that need the default aspects", and an immovable
   type's implementation omits them.
5. **Address stability of `Box`.** Section 3 relies on RFC-0289 section 9's guarantee that a box's target does not move,
   which that RFC's open question 5 leaves undecided.
6. **Linear owners.** An owner field of a linear type is ended only by its value's drop, after its dependents. Whether
   anything else is needed waits for linear types (RFC-0089).
7. **Partial use of dependents in patterns.** Destructuring a value with relative anchors binds dependents whose
   anchors name a field of the destructured value; the rule of section 4 for moving a dependent out applies, and
   patterns need the same statement (RFC-0137, RFC-0109).

---

## Interactions

- **RFC-0067** (integrated). Answers question 7 and question 5 folded into it: relative anchors, loans that travel with
  the value, and the stable-target split. Anchors in field types gain `self.f` (section 2).
- **RFC-0242** (integrated). Question 2 (moving an arena with its boxes inside) is section 3b. Section 5's trusted
  owner bundles become checked for the loan case; the obligation stays for library types over raw storage.
- **RFC-0172** (under review). `Move` is the second default aspect of section 2b; that section's rule that no program
  implements a default aspect gains `Move`'s negative implementation (section 1b).
- **RFC-0289** (under review). `Box<T>` declares `T: ~Move`; section 2a's `OwnsTarget` is required by `StableTarget`;
  section 9's address stability is a dependency (open question 5).
- **RFC-0301** (draft). `&own T` hands over an immovable value without moving it (section 1d).
- **RFC-0122, RFC-0137** (integrated). Loans are re-rooted when a value with relative anchors moves; owners are frozen;
  partial moves of dependents carry their loans.
- **RFC-0143** (draft). Its section 10 capsule for a parser owning its arena is replaced, for the loan case, by sections
  2 to 5. metel-core#2116's custody part is this RFC.
- **RFC-0140, RFC-0003** (drafts). Captured frames are heap values without `Move` (section 7).
- **RFC-0027, RFC-0026** (drafts). Foreign immovable types use `!Move`; relative pointers are an unsafe library type.
- **RFC-0199, RFC-0074, RFC-0139** (drafts). Not covered here: self-referring lazies, parent pointers and graphs.

---

## Specification impact

At integration:

- `spec.types.anchors`: anchors in field types may name `self.f`; `self` alone is an error. Until then, the spec should
  reject `self` in a field type's anchor, so that `&(self.buf) T` is not left undefined.
- `spec.ownership.borrow-checking`: relative loans move with their holder; owners are frozen; partial moves of
  dependents.
- `spec.ownership` (moves): the `Move` aspect, and which operations move.
- Construction (`spec.expressions`): result locations and literals with dependents.
- Drop order: dependents before owners.
- `spec.attributes.lang-items`: the keys `move` and `stable_target`.

---

## References

- RFC-0067 open questions 5 and 7; RFC-0242 question 2 and sections 3, 5 and 6; RFC-0289 sections 2a and 9 and open
  question 5; RFC-0143 section 10; metel-core#2116.
- Rust: `Pin`, `Unpin`, the rejected `?Move` discussions; the `ouroboros`, `self_cell`, `yoke` and `stable_deref_trait`
  crates.
- C++17 guaranteed copy elision; move constructors.
- Zig result-location semantics.
- Mojo `__moveinit__` and types without it.
- Swift `~Copyable`, as the precedent for adopting a default opt-out in std one type at a time.

---

## Decision

**Outcome:** *(pending)*
