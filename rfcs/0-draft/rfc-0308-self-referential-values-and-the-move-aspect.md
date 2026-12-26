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

1. **The spec had a hole.** The anchor grammar accepts `&(self.buf) T` in a field type (`AnchorPlace → ( IDENTIFIER
   | "self" ) ..`, `spec.types.anchors`), while `anchor-lists.legality-1` requires a field path from a binding and a
   field type has none in scope, so the form had no meaning. An interim rule (metel-docs#958,
   `spec.types.anchors.anchors-in-other-types.legality-4`) rejects it until this RFC gives it one. A field's anchor is otherwise a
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
   continuations (RFC-0140) are planned to keep frames on the heap, so that moving the handle does not move the frame;
   section 7 states this as a requirement on them. What remains is data, and a type that cannot move.

---

## 1. The `Move` aspect

**1a. A default aspect.** std declares `@lang::move aspect Move { }` in `std::lang`. It is a default aspect under
RFC-0172 section 2b: implied for every type parameter and associated type, and with RFC-0274 section 9a for every
existential hidden type, and suppressed with
`~Move`. An aspect's `Self` starts without it, as without `Sized`.

**1b. Which types implement it.** The compiler implements `Move` for every type except:

- a struct, enum, tuple, record or array that holds by value a field or element whose type does not implement it;
- a type with an inline self-loan (section 3);
- a type that opts out with a negative implementation, `extend Node: !Move;`, written beside its declaration;
- a type parameter or hidden type bounded `~Move`, where it is not known.

No program writes a positive implementation. RFC-0172 section 2b forbids both implementations of `Sized`, whose
implementation follows from layout alone; for `Move` this RFC makes the negative implementation the way a declaration
gives it up (open question 2 keeps the spelling open). `Copy` requires `Move`, so a generic `T: Copy` is movable.

**1c. What moving is.** A move copies a value's bytes to a new place and ends the old one: a by-value assignment, an
argument, a return of a named value, a capture by value, a move out of a place, and a swap or replacement of a whole
value. Each needs `Move`. A value of a type without it is created in its final place (section 5b) and stays there
until it is dropped.

**1d. What a value without `Move` can do.** It can be borrowed, shared and exclusively, and its fields can be changed in
place through `&var`. It can be handed over without moving through an owning reference, `&own(a) T` (RFC-0301), which
passes ownership and lends the storage. It can live in a `Box`: moving the box does not move its target (RFC-0289
section 9), and taking the target out (`Box::into_inner`, `*b` by value) needs `Move`. It cannot be `Copy`, since a copy
is a move that keeps the source. Assigning to a place that already holds a value, `*p = v` or `*p = Node { .. }`, is
not construction in place: the right side is evaluated before the place (`spec.expressions.assignment`), so for a type
without `Move` it is an error, and replacing an immovable value in place is left open (open question 8).

**1e. Generic code.** A body with `T: ~Move` may borrow a `T`, pass `&T`, `&var T` and `&own T`, and drop one it owns;
it may not move one. Because the bound is implied everywhere, the declarations an immovable value passes through must
suppress it, and this RFC changes these:

- the reference types `Ref`, `RefVar` and `RefOwn` (RFC-0067, RFC-0301) declare `T: ~Move`, and `Deref`,
  `DerefVar` and `DerefOwn` declare `type Target: ~Move` (RFC-0242), so `&*b` works for a `Box<Frame>`;
- `Box<T>` declares `T: ~Move`; `Box::emplace(make)` takes a producer whose result is built in the allocation
  (section 5b), and `Box::into_inner` requires `T: Move`;
- `Option<T>` declares `T: ~Move`; an `Option` of an immovable `T` is immovable, and `take` and `unwrap` require
  `T: Move`;
- the callable aspects' result parameter (`CallOnce<..Args, Ret>`) is `~Move`, since a call's result is built in its
  result location.

A container that moves its elements keeps the implied bound: `List<T>` reallocates. Other std types adopt `~Move` one at
a time, as Swift's adopted `~Copyable`. `Deinit` runs in place, with the `&var self` receiver that metel-core#2414 gives
it, so dropping an immovable value does not move it.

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

Only loans held inside the value travel. A loan is re-rooted by a move only while every holder of it is a field of the
moved value. Copying or reborrowing a dependent out of the value, `let r := s.view`, gives the new holder an ordinary
loan of the original place, `'(s.owner)`, which then blocks moving, replacing or dropping `s` while `r` lives, as any
loan does; `let r := s.view; let q := s; use(r);` is an error at `let q := s`. A value's other anchors, from its type's
anchor parameters, are unchanged by the move.

**2c. Reading a dependent.** A dependent read through a borrow of the value carries that borrow: through `p: &Parser`,
`(*p).nodes` holds references with the anchor `'((*p).arena)`, which lives within `p`'s anchor. A method
`fun first(&self) -> &Node` returns a reference that elision ties to `self`, as any method's.

## 3. The owner's layout decides moves

**3a. Stable targets.** std declares a marker aspect, `@lang::stable_target aspect StableTarget`. It is a trusted
contract weaker than `OwnsTarget` (RFC-0289 section 2a): a growable buffer meets it without owning one target as a
place. Every `OwnsTarget` type meets it, since an owned target does not move with its owner and stays valid while
owned, so std states `extend<P: OwnsTarget> P: StableTarget;` and a type gets it from `OwnsTarget` rather than by a
second promise *(2026-12-26)*. `StableTarget` is the bound for stable dependents; `OwnsTarget` adds the places and
moves of RFC-0289. A type implements it when every referent reachable through
its dereference stays live and at the same address while the value is moved whole and while the value is borrowed
shared. As with `OwnsTarget`, only std implements it (`T0045` elsewhere): the compiler cannot check the promise. Rust's
ecosystem states the same promise as `StableDeref`. Each implementation states the representation it relies on:

- `Box<T>`, through `OwnsTarget`: its target is a separate allocation that a move of the box leaves in place
  (RFC-0289 section 9, guaranteed since its open question 5 was decided, 2026-12-26), and the same for every other
  `OwnsTarget` type, such as `&own(a) T` if RFC-0301 makes `RefOwn` one;
- `List<T>` and `String`: their elements are in a heap buffer that only `&var self` operations (`push`, `pop`,
  `reserve`) reallocate, which a shared loan of the field forbids. RFC-0054 leaves an inline-buffer representation
  open; choosing it would remove these implementations;
- an arena that never moves a chunk, and whose invalidating operations (`reset`) take `&var self` (RFC-0242 sections
  3 and 5, RFC-0143 section 7.3); a referent is eligible only when allocated by an operation that takes `&self`.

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

Each owner field is under the value's own loan from the moment a dependent's initializer takes the loan (section 5a)
until the last dependent that names it has been dropped, including the value's own `Deinit` body and unwinding:

- **Shared** (`&(self.owner)`): the owner may be read through shared paths. It may not be borrowed `&var`, assigned,
  moved out or dropped early, and `&var self` methods may change every other field.
- **Exclusive** (`&var(self.owner)`): the owner is not reachable by its path at all, only through its dependents, since
  a holder of `&var self` would otherwise have two writable paths to it.

So a `Deinit` of `Tokens` cannot call `self.text.clear()`, and a later initializer in the literal cannot reset
`.arena` after `nodes` is initialized.

**Changing a dependent.** Under the present rules a `&var self` receiver conflicts with the value's own shared loan of
its owner, and a reference borrowed through the receiver carries the receiver's call-limited anchor, so
`self.words.push(&self.text[0..3])` would be rejected twice. Proposed:

- a `&var self` receiver of a value with frozen owners grants exclusive access to its other fields, shared access to
  its shared owners and none to its exclusive ones; this access does not conflict with the value's own loans;
- a borrow of this receiver's `self.owner`, taken through the receiver, may be stored in this receiver's dependent
  with the relative anchor, `self.words.push(&self.text[0..3])`;
- a dependent's type is invariant in its relative anchor, so `b.words.push(a.words[0])` stays an error: `a.words[0]`
  has the anchor `'(a.text)`, not `'(b.text)`;
- loans from outside conflict as before: `let r := &t; t.add_word(); use(r);` is an error.

**Separating dependents from owners.** A move, projection or pattern that takes a dependent without its owner gives it
an ordinary loan of the original owner place (section 2b): `let ws := s.words` leaves `s` partially moved and
`s.text` frozen while `ws` lives. One that takes an owner while a dependent naming it is still in the value is an
error, and so is one that would move both apart: a residual (RFC-0137) whose row keeps a dependent keeps its owners,
and a by-value pattern that binds both an owner and a dependent of the same struct or variant is an error until its
meaning is defined (open question 7). Chains and nested owner paths follow the same rule.

## 5. Construction

**5a. Two phases in one literal.** In the direct construction form, the braces a type's own `extend` block may write
(`spec.declarations.records`, privileged representation construction), a literal may initialize a dependent from an
owner initialized earlier in the same literal, which it names `.owner`. Fields are initialized in the order written:

```metel
extend Parser {
    fun new(source: &str) -> Parser := Parser { arena := Arena::new(), nodes := parse(&.arena, source) };
}

extend Tokens {
    fun read(path: &str) -> Result<Tokens, IoError> {
        Ok(Tokens { text := read_file(path)?, words := split_words(&.text) })
    }
}
```

`.owner` must name a field already initialized in the unfinished value. The owner is in the value's storage when the
dependent's initializer runs, and the dependent's anchor is `self.owner` from then on; the loan may not escape the
value. If an initializer exits early with `?` or panics, only the fields already initialized are ended, in reverse order
of evaluation (RFC-0283 section 1). The call form `Tokens(text = .., words = ..)` evaluates every argument before the
value exists and cannot use `.owner`. An enum variant's braces follow the same rule. A dependent initialized from
anything else is checked as an ordinary borrow, and borrowing a value outside the literal under a relative anchor is
an error.

**5b. Result locations.** A value is built directly in its **result location**, without a move, when the literal or
call that makes it is the initializer of a `let`, the operand of a `return` or the final expression of a function or
closure body; the location is forwarded through a call in such a position, so the callee's result is built in the
caller's place. The location is always fresh storage, never a place that already holds a value (section 1d). Zig's
result locations and C++17's guaranteed copy elision are the precedent. `let f := make_frame()` and
`return make_frame()` build in place; `let f := make_frame(); return f;` moves `f` and needs `Move`. Forwarding
through the branches of an `if` or `match` and into a field of an enclosing literal is proposed as well, each branch
or field being such a position. A value without `Move` can be made only in such a position, or by a std operation that
builds into storage, such as `Box::emplace(|| Frame::new())`, whose producer's result location is the allocation.

A stable-owner value such as `Parser` implements `Move`, so its literal may also be built anywhere and moved. A value
with an inline owner, such as `Frame`, may not.

## 6. Drop, copies and clones

- **Drop order.** RFC-0071 section 5 drops fields in declaration order, which would drop an owner (declared first,
  section 2a) before its dependents. For a type with relative anchors the order is changed: each dependent is dropped
  before every owner it names, dependents of a chain from the last to the first, and the other fields keep
  declaration order. A `Deinit` of the value itself runs first, with every field alive and the owners still frozen
  (section 4). A residual's destruction follows its row (RFC-0137 section 5), and the row keeps owners with their
  dependents (section 4).
- **No `Copy`.** A type with a relative anchor is not `Copy`: the copy's dependents would borrow the source's owner.
- **Clones are written.** `derives Clone` is an error for such a type; a written `clone` builds a new owner and new
  dependents, as Rust's `ouroboros` and `self_cell` require of their users.

## 7. Suspended computations and other users

- **Continuations and fibers.** A captured frame that holds a local and a borrow of it is a value with an inline
  self-loan, and so without `Move`. If it lives on the heap and the continuation or fiber handle points to it, as a
  `Box` points to a `Frame`, moving the handle is allowed and no `Pin` is needed. RFC-0140 and RFC-0003 do not yet
  state this, so this RFC places it on them as a requirement: a frame has a stable address from the first borrow of
  one of its locals through suspension, resumption and unwinding, and a runtime that copies active frames into a heap
  object at capture does not meet it. Cloning a continuation whose frames hold loans of their own locals is excluded
  until a rule rebuilds those loans, even when every live value is `Copy` (RFC-0089 section 2.5's test would miss
  it).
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

1. **The spelling of an earlier field in a literal.** `.arena` (section 5a) follows RFC-0123 section 1's dotted row
   labels. Alternatives: naming the field bare (`&arena`), which collides with locals, or `self.arena`, which is the
   receiver in a method.
2. **Opting out of `Move`.** A negative implementation (section 1b) or a class keyword beside `copy` and `linear`
   (`immovable struct Node`). The keyword reads well at the declaration; the implementation reuses an existing form.
   The rule itself, that `Move` is given up by a declaration, is section 1b's; only the spelling is open.
3. **Which std types implement `StableTarget`.** `Box`, `String`, `List` and arenas are proposed. `Rc` keeps its target
   in place, but a borrow of `*rc` is already a shared loan of a value other holders may also reach. `List` relies on a
   shared loan forbidding growth.
4. **By-value `Self` methods.** A method that takes or returns `Self` by value needs `Self: Move` as well as `Sized`;
   RFC-0172 section 2d's sized-only methods would become "methods that need the default aspects", and an immovable
   type's implementation omits them.
5. ~~Address stability of `Box`.~~ Decided 2026-12-26 by RFC-0289's open question 5: section 9's guarantee is made now,
   so section 3 can rely on it.
6. **Linear owners.** RFC-0089 section 2.5 requires a linear value to be ended explicitly on normal paths, so an owner
   that needs an explicit `commit` cannot wait for the aggregate's drop. Proposed: an explicit teardown that ends the
   dependents first and then permits the owner's required ending, in place if it lacks `Move`. Until linear types are
   decided, a linear owner is excluded.
7. **Patterns that separate owners and dependents.** Section 4 rejects a by-value pattern that binds both an owner and
   a dependent. A rule could let both bindings travel together as a new pair of holders, or end the dependent first;
   RFC-0109 section 2.1's borrowed views and RFC-0302's by-value pattern moves are precedents, and neither supplies
   the relative-anchor case.
8. **Replacing an immovable value in place.** Assigning to an occupied place of a type without `Move` would have to
   drop the old value and build the new one in the same storage, with an order of evaluation and a rule for a panic
   between the two. Section 1d makes it an error for now.

---

## Interactions

- **RFC-0067** (integrated). Answers question 7 and question 5 folded into it: relative anchors, loans that travel with
  the value, and the stable-target split. Anchors in field types gain `self.f` (section 2).
- **RFC-0242** (integrated). Question 2 (moving an arena with its boxes inside) is section 3b. Section 5's trusted
  owner bundles become checked for the loan case; the obligation stays for library types over raw storage.
- **RFC-0172** (under review). `Move` is the second default aspect of section 2b. That section forbids implementations
  of `Sized`; for `Move` the negative implementation is the opt-out (section 1b).
- **RFC-0289** (under review). `Box<T>` declares `T: ~Move`; `StableTarget` is a contract separate from section 2a's
  `OwnsTarget`; section 9's address stability is a dependency (open question 5). The arena-box case of section 10.1,
  a box whose allocator parameter carries the loan of an arena, is the custody case this RFC is to settle with
  relative anchors on the arena field.
- **RFC-0071, RFC-0283.** The field drop order changes for types with relative anchors (section 6); a literal that
  exits early ends its initialized fields as RFC-0283 section 1 does.
- **RFC-0067, RFC-0242, RFC-0301** for the `~Move` opt-outs of section 1e, and **RFC-0054** for the `List`
  representation that `StableTarget` relies on.
- **RFC-0140, RFC-0003** (drafts). The frame-stability requirement of section 7.
- **RFC-0301** (draft). `&own T` hands over an immovable value without moving it (section 1d).
- **RFC-0122** (integrated), **RFC-0137** (implemented). Loans held inside a value are re-rooted when it moves; owners
  are frozen; a dependent taken out holds an ordinary loan of its owner place; residuals keep owners with dependents.
- **RFC-0143** (draft). Its section 10 capsule for a parser owning its arena is replaced, for the loan case, by sections
  2 to 5. metel-core#2116's custody part is this RFC.
- **RFC-0027, RFC-0026** (drafts). Foreign immovable types use `!Move`; relative pointers are an unsafe library type.
- **RFC-0199, RFC-0074, RFC-0139** (drafts). Not covered here: self-referring lazies, parent pointers and graphs.

---

## Specification impact

At integration:

- `spec.types.anchors`: anchors in field types may name `self.f`; `self` alone is an error. This replaces the interim
  rule `anchors-in-other-types.legality-4` (metel-docs#958), which rejects them until then.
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
