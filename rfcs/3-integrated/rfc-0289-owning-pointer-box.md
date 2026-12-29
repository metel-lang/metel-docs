---
id: rfc-0289
title: "Owning Pointer: Box"
date: '2026-12-14'
coverage:
  "1": { spec: "spec.types.box.the-type.legality-1" }
  "2": { spec: "spec.types.box.places-through-a-box.legality-2" }
  "2a": { spec: "spec.types.box.places-through-a-box.legality-1" }
  "3": { spec: "spec.ownership.narrowing.legality-8" }
  "4": { spec: "spec.types.box.drop.dynamics-1", deferred: [{ ref: "rfc-0283", what: "cleanup of a box when a panic unwinds" }] }
  "5": { spec: "spec.types.box.aspects.legality-1", deferred: [{ ref: "rfc-0080", what: "`Send` and `Sync` for `Box<T>`" }] }
  "6": { spec: "spec.types.box.unsized-targets.legality-1", deferred: [{ ref: "rfc-0143", what: "runtime-length `Box<[T]>`" }, { ref: "rfc-0274", what: "owned `dyn A` in a box" }] }
  "7": { spec: "spec.ownership.ownership-classes.legality-8" }
  "8": { spec: "spec.types.box.the-type.dynamics-1" }
  "9": { spec: "spec.types.box.representation.legality-1" }
  "10": { kind: untestable, reason: "Section 10 decides how std implements Box (native until RFC-0143 and RFC-0026), not a language rule." }
  "11": { kind: untestable, reason: "Section 11 describes the Metel-Core lowering, an internal representation." }
  "12": { kind: untestable, reason: "Section 12 is the integration list of this RFC." }
status: integrated
bucket: core
updated: '2026-12-26'
tracking: 'https://github.com/metel-lang/metel-core/issues/2516'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2596'
impl_status: not-started
---

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15). Section 10.1
> revised the same day: the language owner set the allocator direction, `Box<T, A>` with elision meaning "any allocator".
> Its anchor spelling follows RFC-0067 (2026-12-21): `ArenaRef<'a>`, and `ArenaRef<'(arena)>` for a loan of the
> binding `arena`. Open question 8 (2026-12-21) points to RFC-0301, the owning reference `&own(a) T`.

> **Revised (language owner, 2026-12-23).** Checked against the integrated memory model (RFC-0122, RFC-0067, RFC-0242).
> Places through a box come from a general marker aspect, `OwnsTarget` (section 2a), not from `Deref`, which lends the
> whole box. Moving out through `*b` is allowed, as an ordinary partial move (section 3). `Box` stays in the Memory model
> settlement stage, for sized `T`; unsized values (section 6) wait for RFC-0172 and RFC-0274.

> **Revised after the adversarial review (language owner, 2026-12-26).** The class of `Box<T>` is computed from its
> target, so a box of a linear value is linear (section 1). The partial-move rules extend to nested place paths, through
> fields and through `*b`, for every aggregate (section 3). Writing, drop, the release, unwinding (with RFC-0283),
> `OwnsTarget`'s precedence over the `deref` lowering, zero-sized targets, `Clone`, `Send` and `Sync` are stated
> precisely (sections 2 to 5 and 9), and section 12 is an integration list. Parts owned by other RFCs moved to them:
> runtime-length `Box<[T]>` and the allocator parameter (section 10.1) to RFC-0143, `Box<str>` to RFC-0277, `Box<Dyn<A>>`
> and the owned-`dyn` options to RFC-0274. Section 6 keeps the owning `CoerceUnsized` contract and `Box<[T; N]>` to
> `Box<[T]>`, now that RFC-0172 is integrated.

> **Status — accepted (2026-12-26).** Accepted by the language owner after two review rounds; open questions decided

> **Status — integrated (2026-12-26).** Integrated into the spec: types/box.md and amendments

## Summary

`Box<T>` owns one value of type `T` stored in its own heap allocation. Moving a box moves a pointer, not the value. Dropping
a box drops the value and frees the allocation. A box can hold a value whose size is not known at compile time (`Box<str>`,
`Box<[T]>`, `Box<dyn A>`). It is the indirection that a recursive type goes through.

`Box` is a type of `std::core` and a language item. This RFC states the rules that the language guarantees for it. It does
not decide how std implements it. In Metel-Core it is the primitive owning pointer that the formal model is built on
(RFC-0241 section 5).

Nothing here is accepted or implemented. All syntax not already in the spec is illustrative.

---

## Motivation

1. **There is no owning pointer.** A program cannot put one value on the heap and own it. The attempts so far were
   refused or superseded. RFC-0028 (`@T`) and RFC-0047 (its completeness) were refused. RFC-0063 (`@a T`, allocator
   handles) was refused when the language owner dropped the universal storage identity `@s` and `T@a` placement on
   2026-11-20 (metel-core#2116). RFC-0143's rewrite names `Box` only as an example of a library type over raw storage.
2. **Recursive types are undefined.** Nothing in the spec says whether a type may contain itself. The interpreter
   accepts `enum Tree { Leaf, Node { left: Tree, value: i64, right: Tree } }` and runs it, because it puts every value
   on the heap. It also accepts `struct Node { value: i64, next: Node }`, which no program can construct. A compiled
   backend cannot give either a size.
3. **Drafts rested on the refused `@a T`.** RFC-0076, 0113, 0124, 0139 and 0172 use it, most often for "one owned value
   in one allocation", and need something to be rewritten against. RFC-0067 and RFC-0122 have been rewritten and
   integrated without it.
4. **Unsized values need an owner.** RFC-0172 introduces unsized types, RFC-0277 an owned non-growable text, RFC-0124
   owned slices and RFC-0274 owned existentials (its open question 7). Each needs a pointer that owns a value whose size
   is known only at run time.
5. **The formal model needs an owned heap location.** RustBelt's λRust has a primitive owning pointer. Proving anything
   about heap ownership in Metel-Core should not wait until raw storage and unsafe code are specified and verified.

---

## Proposal

### 1. The type and its construction

```metel
let b: Box<i64> := Box::new(42);
let t := Box::new(Tree::Leaf);
```

- `Box<T>` is declared in `std::core` and is in the prelude.
- `Box::new(value: T) -> Box<T>` allocates, moves `value` into the allocation, and returns its owner. `Box(v)`, through
  a custom construction interface, comes with RFC-0114 (its section 1.2), and then replaces `Box::new` (open question 4). When the
  allocation fails, `new` panics (section 8) and `value`, which it still owns, ends with the unwinding as an owned
  argument does (RFC-0283).
- A box is never null and holds an initialized value whenever it is used as a whole (section 3). There is no empty box.
- **Class.** `Box<T>` is never `Copy`. Its ownership class is computed from its target, as a generic type's class is
  computed from its owned fields (`spec.ownership.ownership-classes.legality-7`): affine when `T` is affine or `Copy`,
  linear when `T` is linear, and `Box<T>: Discard` exactly when `T: Discard`. A box's own fields (a pointer) cannot
  stand for what it owns, so the computation reads the target. Until the linear release every type is `Discard`, so every
  box is affine.

### 2. Places through a box

`*b` names the value in the box. It is a place in the same sense as `*r` for a reference (RFC-0110). A box owns its value
in the way a struct owns a field, so access follows the permission of the path to the box, not a permission stored in
the type:

| Path to the box | Read `*b` | Write `*b = v`, `b.field = v` | Borrow `&*b` | Borrow `&var *b` |
|---|---|---|---|---|
| `let b` | yes | no | yes | no |
| `var b` | yes | yes | yes | yes |
| `r: &Box<T>` | yes | no | yes | no |
| `r: &var Box<T>` | yes | yes | yes | yes |

- **Reading.** Through a reference to the box (`r: &Box<T>`, `r: &var Box<T>`), reading `*b` as a value copies it, so it
  needs `T: Copy`, as reading `*r` does; nothing moves out through a reference
  (`spec.ownership.references-and-moves.legality-1`). Through an owned path (`let b`, `var b`), reading `*b` of a
  non-`Copy` type moves it out (section 3).
- **Paths through references.** The permission is the path's: `**r` for `r: &var Box<T>` may be reborrowed and
  written, a non-`Copy` target is not moved through it, and a shared reference anywhere on the path forbids writing.
- **Writing.** `*b = v` evaluates `v` and the place `*b` first, then takes out what of the old value is still
  initialized, stores `v` in the same allocation, and drops what it took out, so the box holds an initialized value
  throughout, as a slice element does (`spec.types.sized.unsized-places.legality-2`); a panic in that drop leaves `v` in
  place. What is still initialized is the state on the path taken (section 3): all of the old value, the fields not
  moved out of it, or nothing, when `*b` was moved out, and then the assignment only refills. Dropping what was taken out
  needs it to be `Discard`: a linear target is moved out first.
- **Selectors auto-dereference.** Field access, field assignment, indexing and method calls reach through a box as they
  reach through a reference (RFC-0110). `b.x` is `(*b).x`.
- **Borrowing.** A borrow of `*b` or of a place inside it is a loan of that place, a place of `b` (section 2a). While it
  lives, `b` cannot be moved, dropped or written as a whole, as for a borrowed field. Places under a box are disjoint in
  the same way as fields: `&var (*b).x` and `&var (*b).y` can be held together. A loan of a place under a local box
  cannot outlive the box (`spec.ownership.borrow-checking.outlives.legality-2`).
- **No implicit conversion to a reference.** A `&Box<T>` is not passed where a `&T` is expected; write `&*b`. Whether a
  general conversion through `Deref` exists applies to every type that has one, not to `Box` alone.

### 2a. Owning its target: `OwnsTarget`

`Deref` and `DerefVar` (RFC-0242) cannot give section 2: `deref_var(&var self)` lends the whole box, so through them
`&var b.x` and `&var b.y` conflict, as they do for a guard. A box holds its target the way a struct holds a field, and
says so with a marker aspect the compiler checks, as `Reborrow` is (RFC-0242 section 1a):

```metel
@lang::owns_target aspect OwnsTarget requires DerefVar { }     // declared by std
extend<T: ~Sized> Box<T>: OwnsTarget;
```

For a value `b` of a type that implements `OwnsTarget`, `*b` is a place of `b`, as a field is:

- **Places.** A place under `*b` is a place of `b` for the borrow checker (RFC-0122 section 1): borrowing it issues a loan
  of that place, without a call to `deref` or `deref_var`, and disjoint places under `*b` are disjoint loans.
- **Precedence.** Where the type is known to implement `OwnsTarget`, the operator `*b` and selector auto-dereference
  denote this place, in place of the `*b.deref()` and `*b.deref_var()` lowering of
  `spec.ownership.dereference.deref-and-derefvar.legality-1`. An explicit call `b.deref()` or `b.deref_var()` stays an ordinary method call
  and borrows the whole box.
- **Moves.** `*b`, and a place under it, can be moved out as a field is, by the partial-move rules for nested places
  (section 3): `b` is partially moved until what was moved out is assigned again.
- **Drop.** Dropping `b` drops what of `*b` is still initialized and then releases the storage (section 4).
- **Layout.** The type holds its target through an indirection: its size does not depend on the target's, so the
  recursive-type rule (section 7) counts it as one.
- **Generic code.** Through a bound `T: Deref` or `T: DerefVar` only `deref` and `deref_var` are seen; the place rules
  apply where the type is known to implement `OwnsTarget`, a bound `P: OwnsTarget` included, so
  `fun take<P: OwnsTarget>(p: P) -> P::Target` moves the target out of any owner.

The aspect promises that the value owns its target alone; that the target is not moved when the value is moved; that
the target's storage stays valid while the value owns it, released by the value's drop or, when the storage is lent
(an arena's chunk, a lender's place), by its owner only after the loan the value holds has ended; that `deref`,
`deref_var` and the place of this section reach the same target; and that the type is not `Copy` and lends its target
only by the loans of this section. *(Relaxed 2026-12-26 from "released only by the value's drop", which a box in an
arena does not meet: its storage is reclaimed by the arena's reset, which its loan keeps from happening.)* The compiler cannot check that, so
**only the standard library may implement `OwnsTarget`** (`T0045` elsewhere), and it states the promise for `Box` as a
trusted fact. A later RFC may let unsafe code (RFC-0026) make the same promise for a type over raw storage (RFC-0143), as
metel-core#2574 proposes for destructors. The rule names no type: `Box` gets it by implementing an aspect, and another
std owner can do the same.

**Other owners (2026-12-26).** The aspect fits a type that owns exactly one target alone, at a place that does not
move with the owner. Candidates, each for its own RFC to decide:

- `Box<T, A>` in every allocator, arenas, pools and slabs included (RFC-0143 section 9.4);
- the owning reference `&own(a) T`, `RefOwn` (RFC-0301), whose partial moves (its open question 2) would then follow
  section 3's rule;
- RFC-0143's `Owned<T, A>` (section 6.4), the raw-storage owner a `Box` written over raw storage holds as its field;
- a uniquely owned reference-counted value (Rust's `UniqueRc`), before it is shared;
- `List<T>` and `String` with an unsized target (`[T]`, `str`), of small gain, since a place under `[T]` already borrows
  the whole indexed place and no element is moved out.

It does not fit `Rc` and `Arc` (the target is shared), guards (the target is not theirs), inline containers (the target
moves with the owner; plain fields already give them places), `ManuallyDrop`-like wrappers (their drop differs), or lazy
cells (the target may be absent). Every type that implements it keeps its target at a stable address, so it also meets
RFC-0308's weaker `StableTarget`, which states that relation.

### 3. Moving out

`*b` is a place of `b` (section 2a), so it moves out as a field does, by the partial-move rules (RFC-0137), with no rule
for `Box`:

```metel
var b := Box::new(Pair(left = String::from("a"), right = String::from("b")));
let l := b.left;          // moves `(*b).left`; `*b : Pair.{ .right }`, `b` is partially moved
consume(b);               // error: `Box<Pair>` names a whole `Pair`
let r := *b;              // moves the residual out: `r : Pair.{ .right }`; `b` holds no value
let q: Pair := r;         // error: a narrowed `Pair` where a whole one is required
*b = Pair(left = l, right = r.right);   // `b` is whole again
let p := *b;              // moves the whole value out; `b` holds no value
*b = p;                   // `b` is whole again
```

**Nested places (an amendment to RFC-0137's narrowing).** The partial-move rules apply to a place path of any depth,
through fields and through `*b` of an `OwnsTarget` type, for every aggregate and not for boxes alone. They are the
in-place narrowing of a field of a field that `ownership/partial-moves/narrowing.md` leaves out, and their spec text
replaces that exclusion. They are the non-escaping base of RFC-0150 (nested row narrowing), which keeps the residual
types that let a partially consumed nested value escape, and extends these rules:

- Moving `s.b.left` out leaves `s`, `s.b` and `*s.b` partially moved. Two states are tracked for each place:
  whether it is **definitely initialized**, which the checks below use (after a join, only if it is on every incoming
  path; a loop is checked as for a binding), and whether it is **maybe initialized**, which cleanup uses. A place that
  is maybe but not definitely initialized, as `*b` after `if c { consume(*b); }`, is dropped or replaced according to
  the path taken, by a flag kept at run time where the paths differ.
- **No `Deinit` on the path.** Moving out a place under an aggregate needs every aggregate between the moved place and
  the binding to have no `Deinit` (`spec.ownership.partial-moves.legality-2` applied at each level). `Box` has none of
  its own. So no destructor is ever dispatched on a nested residual: GAP-OWNERSHIP-003's projected receivers stay out of
  this rule.
- A use of a place as a whole (a read, a move, a borrow, a method receiver, an argument) needs every place under it
  initialized. An initialized place under a partially moved one may still be used: `&s.b.right` after `s.b.left` was
  moved. An assignment to a moved-out place refills it, and drops nothing.
- On every exit, normal or by unwinding, cleanup drops exactly the places still initialized on that path, then releases
  each box on the path whose storage it owns.
- **Which residuals can move out.** A residual is an ordinary value
  (`ownership/partial-moves/narrowing.md`): a place of a struct or record type whose own fields were moved out has a
  narrowed type (`Pair.{ .right }`, RFC-0137) and can be moved out, bound, passed or returned at that type, at any depth.
  So `let r := *b` after `b.left` was moved gives `r : Pair.{ .right }` and leaves `b` with no value, and
  `let r := *s.b` after `s.b.left` does the same. What has no type yet is a residual that holds a partially moved place
  deeper down: `b` itself while `*b` is partial, since `Box<T>` names a whole `T`, and `s` after `s.b.left`, which would
  be `Outer.{ b: Box<Pair.{ .right }>, .tag }`. Such a place is not passed, returned, stored or moved as a whole until
  it is whole again, or until the partial part is moved out of it; its cleanup stays with the binding. Those nested
  residual types are RFC-0150's. *(Corrected 2026-12-26: an earlier wording also refused moving `*b` out at its
  narrowed type, which the integrated narrowing rules allow.)*

**What may move.** The rules of the partial-moves chapter apply unchanged under a box:

- A field of a `Deinit` type is not moved out (`spec.ownership.partial-moves.legality-2`), except as that chapter allows.
  A `deinit` with a projected receiver (GAP-OWNERSHIP-003) is not opened by this RFC.
- A field of a target that is not known `Discard` is not moved out
  (`spec.ownership.ownership-classes.legality-6`).
- **The whole target always may be moved out**, `let x := *b` on a box whose target is linear included. This is not a
  partial move of a nominal aggregate in the sense of `ownership-classes.legality-6`: it transfers the target's whole
  obligation to `x`. A box whose target is moved out, on every path, holds only its allocation, and dropping it releases
  the allocation and needs no `Discard`, in generic code too: a generic body that moves `*b` out of a `Box<T>` and then
  lets the box go needs no `T: Discard`. Other aggregates on the path keep their restrictions.

**After a move.** Moving `*b` out leaves the allocation with the box: dropping it then releases the allocation and drops
nothing, whatever the box's class, and assigning `*b` again refills it. `Box::into_inner(b: Box<T>) -> T` consumes the
box, moves the value out and releases the allocation at once, for use as a function value and where a move from `*b`
would read less clearly.

A box is never empty when it is used as a whole: the rules above make an emptied box unusable until it is filled, so
section 1's guarantee holds for every box a program can observe.

### 4. Drop

Dropping a box drops its value, which runs the value's `Deinit` (spec `ownership/drop.md`), and then releases the
allocation. The release belongs to the box's drop, wherever the box is dropped: at the end of a scope, as a temporary,
as a discarded argument or an overwritten binding. Replacing the target (`*b = v`) releases nothing.

`Box<T>` has no `Deinit` that a program can call or replace. When the value, or part of it, was moved out (section 3),
dropping the box drops only what is still initialized and then releases the allocation.

**The drop fact this RFC declares** (`spec.ownership.borrow-checking.liveness.legality-4`, added 2026-12-23): dropping a
global-heap `Box<T>` uses what dropping what it holds uses, and no other anchor. It is trusted, not checked against a
body, and applies whatever `Box`'s fields are declared as (`liveness.legality-2`, clause 1). By the state of the target on
the path:

1. **Whole target.** What dropping the `T` uses.
2. **A residual of the target.** What dropping the residual uses, by the dispatch rule for a narrowed residual
   (`spec.ownership.drop-dispatch-against-a-narrowed-residual.dynamics-1`): a `Deinit` of `T` whose required fields are
   still initialized runs on the residual, and its uses count, anchors of the fields its receiver keeps included, before
   those of the fields still initialized. Counting only the remaining fields would miss a guard's destructor that reads
   an `&String` it kept while an unrelated field was moved out.
3. **No target** (moved out). Nothing: releasing the allocation uses no anchor.

In generic code the fact is applied at the definition, with `T`'s drop uses unknown (`liveness.legality-2`). Two tests
pin it: a boxed guard whose `deinit` reads a borrowed `&String` keeps that loan live until the box drops, so mutating the
string before then is an error; and a `Box<&String>` may be dropped after the string's scope ends, since dropping a
reference uses no anchor.

A box in another allocator, `Box<T, A>` (RFC-0143 section 9.4), has no fact until RFC-0143 states one (its open question
10, proposed in metel-docs#946); until then it is a type whose destruction is not known. RFC-0143 section 6.4 (proposed
2026-12-24) replaces this fact with an instance of one rule: `Box<T, A>` holds an `Owned<T, A>` and has no `deinit`, so it
is checked by its field, and the field's drop uses what dropping its `T` uses plus `A`'s anchors and release row. The
cases above then give the target's part only: `*b` is the value `b.target` holds, and the release capability's anchors
are used through the release in every case, case 3 included.

**Unwinding.** The cleanup of a box during a panic is RFC-0283's and enters with it; until then a panic ends the program
(the runtime panic rule), and nothing here runs. With RFC-0283: before user code runs in a box's drop, the target counts
as ending, so it is never ended twice; when its destructor or one of its fields' panics, its remaining fields, or the
remaining elements of a `Box<[T]>` (section 6), are still dropped, and the allocation is released exactly once, after
them. A box provided natively (section 10) runs this cleanup on the Metel side, so no panic crosses a native boundary
(RFC-0283 section 1).

### 5. Aspects

- `Box<T>: Clone` where `T: Clone`, for a sized `T`. `clone` makes a new box holding `(*b).clone()`, by the rules of
  `Box::new` (section 1) and section 8. `Clone::clone` returns `Self`, so it is a sized-only method
  (`spec.types.sized.the-sized-aspect.legality-6`), and a `Box<[T]>` has no `Clone` from this rule; a later RFC may give it
  one with RFC-0143's buffers.
- `Box<T>` is never `Copy` (section 1); its declaration says so, and no `Copy` implementation is possible.
- Equality, order, hashing and `Display` forward to the value, where `T` has them (RFC-0062, RFC-0168, RFC-0176).
- **`Send` and `Sync`** wait for RFC-0080. For the global-heap box they follow the target, since its release may run
  on any fiber. A box in another allocator (RFC-0143) also needs its release capability to be movable or shareable
  across fibers, as RFC-0080 section 3.4 requires of region pointers.

### 6. Unsized targets

With RFC-0172, `T` may be unsized: `Box` is declared `Box<T: ~Sized>` and implements `CoerceUnsized`
(`spec.types.sized.pointers-to-unsized-values.legality-1`), so its target may be `[T]`, and later `str` (RFC-0277) or an
existential (RFC-0274).

| Type | Holds | The box is |
|---|---|---|
| `Box<T>`, `T` sized | one value | one pointer |
| `Box<[T]>` | a run of values, fixed in length once made | a pointer and a length |

**Owned by other RFCs** *(moved 2026-12-26, language owner, after the adversarial review)*. This section gives the
owning-pointer contract and the one conversion that needs nothing else, `Box<[T; N]>` to `Box<[T]>`. The rest belongs
to the RFCs that own their parts:

- making a `Box<[T]>` of a length known only at run time, from a `List<T>` or a builder: RFC-0143 section 6.6;
- `Box<str>`, its construction from a `String` and its metadata: RFC-0277 sections 1 and 2;
- `Box<Dyn<A>>`, packing into it, its table and destructor, and migrating owned `dyn A` by value: RFC-0274 section 8
  (the options once listed here are its rule 8).

The rules:

- **The contract of `CoerceUnsized`.** `extend<T: ~Sized> Box<T>: CoerceUnsized;` for the global-heap box. The target is
  `T`. The box holds a pointer to the target with its metadata. The conversion keeps the address, the provenance, the
  anchors and the release authority; the box is later released by the same protocol, which reads the length it needs
  from the metadata, a length of zero included. A box in another allocator, `Box<T, A>`, implements it in RFC-0143
  section 9.4, keeping `A`; `Rc`, `Arc` and raw pointers (RFC-0026) get the same rules by implementing `CoerceUnsized`,
  each in its own RFC.
- **The conversion.** `Box<[T; N]>` converts to `Box<[T]>` by the unsizing conversion
  (`spec.types.sized.unsizing.legality-1`), with `[T; N]` unsizing to `[T]` (`spec.types.sized.unsizing.legality-3`),
  for every `T`. It applies at that rule's positions and limits only: a binding, a `var` reassignment, an argument, a
  return value, a `break` value, an ascription, a struct-literal field and an array-literal element, with the
  aspect-object restrictions (`spec.declarations.aspects.dyn-aspect.legality-6`), so a heterogeneous array literal
  converts its elements only where it is bound with a declared element type. The conversion consumes the box: it is a
  move of the source, so a later use of the source is an error, and a live loan of a place under the target forbids it.
  The target stays in place, and the metadata is the element count `N`, a `u64`, zero included.
- **One pointer deep.** `Option<Box<[i64; 3]>>` does not become `Option<Box<[i64]>>`, nor `&Box<[i64; 3]>`
  `&Box<[i64]>`, and a callable's parameters and result never convert (`spec.types.sized.unsizing.legality-2`); a
  program converts the inner value after a `match` or inside a `map`.
- **Construction.** An expected type does not instantiate a sized parameter with an unsized type: with `Box<[i64]>`
  expected, `Box::new([1, 2, 3])` infers `T = [i64; 3]` from its argument, and the result then converts.
  `type R<T> := Box<T>` makes `R<[i64]>` an error, since its `T` is sized.
- **Places.** `*b` for `b: Box<[T]>` is an unsized place (`spec.types.sized.unsized-places.legality-1` and
  `legality-2`): it is borrowed, indexed and sliced, and a borrow of an index or a range borrows the whole indexed place;
  it is not read, moved or assigned as a whole; nothing is moved out of an element or a place under one, so the elements
  are always all initialized; an element is assigned only when `T: Discard`. Moving out through `*b` (section 3) applies
  to a sized target only.
- **Dropping.** Dropping a `Box<[T]>` drops its `len` elements in order and then releases the storage (section 4). A
  zero-sized `T` is dropped `len` times: its `Deinit` runs once per element.
- **Obligations.** Unsizing keeps what the value owes (`spec.types.sized.unsizing.legality-2`): a `Box<[T]>` of a linear
  `T` is linear (section 1), so a program must consume it. Until an operation that consumes each element of a `Box<[T]>`
  is specified, such a box can be built but not ended, which is an error where it would be dropped (open question 9).
- **Programs.** A result of type `[T]` whose slice borrows a local cannot become `&[T]`; RFC-0172 section 6's tool
  reports it, and `Box<[T]>` is one of the two owners it offers, with `List<T>`.

### 7. Recursive types

A struct, enum, record or tuple type may not contain itself by value, directly or through other types held by value
(fields, payloads, tuple elements, `[T; N]`). The spec already rejects it, with `T0064`
(`spec.modules.checking-order.legality-4`). It may contain itself through an indirection: `Box<T>`, `List<T>`, or a
type that holds one of them, such as `Option<Box<T>>`. A type implementing `OwnsTarget` is an indirection by section 2a,
not by its name.

```metel
enum Tree {
    Leaf,
    Node { left: Box<Tree>, value: i64, right: Box<Tree> },
}

struct Node { value: i64, next: Option<Box<Node>> }
```

A rejected type is reported at its declaration, naming the path that leads back to it, and the message suggests `Box`.

`Tree` has no type parameters, so its class is declared (affine) and checked against its fields; `Box<Tree>`'s class is
computed from that declared class (section 1), so the check needs no fixpoint. A generic recursive type does: in
`struct Node<T> { value: T, next: Option<Box<Node<T>>> }`, `Node<T>`'s class depends on `Box<Node<T>>`'s, which is
`Node<T>`'s again. Its class is the least restrictive class consistent with its fields, with a recursive occurrence
taking the class being computed, so `Node<T>` is linear exactly when `T` is. Only an indirection can close such a cycle
(a recursion by value is `T0064`), and the class computation, unlike layout, does not reject it. Construction, `Box::new(Tree::Leaf)`,
and destruction, which drops each node's boxes and then releases it (section 4), follow the ordinary rules.

| Option | `Node { left: Tree, .. }` | For | Against |
|---|---|---|---|
| **A. Rejected** | an error; write `Box<Tree>` | The allocation is visible; one rule for every compiled type | Today's programs with recursive types change |
| **B. Marked** | accepted when the variant or enum is marked, as Swift's `indirect Node` | The allocation is still visible, written once at the declaration instead of in every constructor and pattern | A second spelling of a box, for enums only; the marked payload is not a `Box` that can be moved out or borrowed as one |
| **C. Automatic** | the compiler inserts the indirection | No change to programs | An allocation nobody wrote; the size of a type depends on a hidden choice |

Decided: A (language owner, 2026-12-26, open question 2), with B a close second. A keeps one mechanism; B reads better in programs that build and match trees, which is
most programs with recursive types. B can be added later on top of A, as a spelling that lowers to a `Box` field, so
choosing A first loses nothing. The interpreter accepts recursive types today, so either is a change, and the fixture
corpus has to be searched for them before the rule lands.

### 8. Running out of memory

`Box::new` panics when the global heap refuses an allocation, as `List` growth does; with RFC-0283 that panic unwinds,
and the value passed to `new` ends with it (section 1). A failure of the runtime's own allocation is fatal, not a panic
(RFC-0283). A fallible form that returns a `Result` belongs with allocators (RFC-0143).

### 9. Representation

- A box of a sized type is one pointer, never null and aligned for `T`. A box of an unsized type is a pointer and the
  metadata of section 6.
- **Zero-sized targets.** A box whose target has size zero (a zero-sized `T`, or a `[T]` of length zero or of a
  zero-sized `T`) allocates nothing: its pointer is an aligned, non-null address that no allocation owns, and `Box::new`
  and the release skip the allocator. The value is still created and dropped (its `Deinit` runs, once per element for a
  slice). Two such boxes may have the same address; the uniqueness of section 2a is of the value each box owns, not of
  its address.
- `Option<Box<T>>` has the size of `Box<T>`: `None` uses the null value that a box never has.
- The address of the value does not change while the box is moved. A program cannot observe this until raw pointers
  exist (RFC-0026), and it is what owning custody (metel-core#2116) and C interop (RFC-0027) need.

These are guarantees, not hints, made now (language owner, 2026-12-26, open question 5): self-referential values
(RFC-0308), owning custody and C interop build on the stable address. The cost is accepted: a box is never moved by a
collector and never stored inline (RFC-0143 section 9.4, rule 7). A zero-sized target's address is stable too, though
it may be shared (above). The general layout rules that these guarantees belong to have no RFC yet.

### 10. Built in or library

`Box` is a language item of `std::core` (RFC-0249). The rules above are what the language guarantees about it.

- **No type-name rules in the checker.** Every rule here is a general mechanism that `Box` uses: places, moves and
  layout through `OwnsTarget` (section 2a), dereference through `Deref` and `DerefVar` (RFC-0242), the unsizing
  conversion (RFC-0172), the computed class (section 1), and the recursive-type rule, which counts `Box` as an
  indirection because it implements `OwnsTarget`, not because of its name. Another std type that implements the same
  aspects gets the same behaviour.
- **Implementation.** Std implements `Box` over raw storage once raw storage (RFC-0143) and unsafe code (RFC-0026) exist.
  Until then the implementation provides it natively, as it provides `List` today, with the cleanup of section 4 on the
  Metel side.
- **The global heap only.** `Box<T>` allocates on the global heap. Boxes in an arena or a custom allocator are RFC-0143's,
  as an allocator parameter `Box<T, A>` whose direction is its section 9.4 *(moved there from this section 10.1,
  2026-12-26)*. This RFC does not rule that extension out. It makes no promise about how a signature written with
  `Box<T>` reads once `A` exists: elision there changes some programs (`fun pick(a: Box<i64>, b: Box<i64>) -> Box<i64>`
  becomes ambiguous), and the migration is RFC-0143's.

### 11. In Metel-Core

Core has a primitive owning pointer, written `own T` here, and `Box<T>` lowers to it. Core's rules for `own T`:

- allocate and initialize in one step; release when the pointer is dropped or consumed, after what of its value is
  still initialized is dropped, whether or not the value was moved out
- a place `*p` that projects like a field, with initialization tracked through it (section 3)
- ownership of the allocation transfers with the pointer, and the pointer is never duplicated

This is λRust's `own` type, and it gives the formal model (RFC-0241 sections 5.5 to 5.7) heap ownership before raw
storage and unsafe code are modelled. Library handles over raw storage are proved sound later, as trusted abstractions
(RFC-0241 section 5.4). RFC-0301's owning reference proposes a separate `deref_own` lowering; this RFC's lowering does
not depend on it, and the two are reconciled when RFC-0301 is.

### 12. Integration

When this RFC is accepted, the spec gains:

1. **A chapter `types/box.md`**: the type, `Box::new` and `into_inner`, the computed class, places through a box,
   writing, moving out, drop and the release, aspects, the owning `CoerceUnsized` contract and the `Box<[T; N]>` to
   `Box<[T]>` conversion, `Box<[T]>` places and drop, zero-sized targets and representation.
2. **`ownership/partial-moves/`**: the two states (definite and maybe initialized), replacement of a partially or
   conditionally initialized place, no `Deinit` on the path, one-level residuals moving out at their narrowed type at any
   depth, and places holding a deeper partial move staying put until whole (section 3).
3. **`attributes/lang-items.md`**: the keys `box` and `owns_target`, and their declarations,
   `@lang::box struct Box<_T: ~Sized> { .. }` and `@lang::owns_target aspect OwnsTarget requires DerefVar { }`.
4. **`ownership/dereference.md`**: the precedence of the `OwnsTarget` place over the `deref` lowering (section 2a).
5. **`ownership/partial-moves/narrowing.md`**: narrowing of nested place paths (section 3), replacing its exclusion.
6. **`ownership/classes.md`**: `Box`'s class computed from its target (section 1), by the existing rule for generic
   types; the class of a recursive generic type through an indirection (section 7); and the two exceptions of section 3,
   whole-target extraction out of a box not being a partial move under `legality-6`, and a box with no target needing no
   `Discard` to drop.
7. **`ownership/borrow-checking.md`**: the three cases of the drop fact in `liveness.legality-4` (section 4).
8. **`types/sized.md`**: `Box` among the `CoerceUnsized` implementations (`pointers-to-unsized-values.legality-1`).
9. **`modules/module-graph.md`**: an `OwnsTarget` type as an indirection for `T0064`
   (`spec.modules.checking-order.legality-4`, section 7), and that a class cycle through an indirection is not a
   checking-order cycle.
10. **`runtime.md`**: allocation failure in `Box::new` (section 8). The unwinding cleanup of section 4 enters with RFC-0283.

Each new rule gets a `blocked` exemption on the implementation issue, a Pending marker where the interpreter differs, and
a `pending:` fixture. Then the single-owner uses of `@a T` in RFC-0067, 0076, 0113, 0122, 0124, 0139 and 0172 are
rewritten as `Box<T>` (metel-core#2517). Implementation follows the rewrite (Core representation, then
Ownership-explicit core); the current interpreter keeps running programs, since it already puts every value on the heap.

---

## Prior art

Mainstream languages handle an owned heap value in one of four ways.

| Approach | Languages | How | What Metel takes from it |
|---|---|---|---|
| **Explicit owning pointer** | Rust `Box<T>`; C++ `std::unique_ptr<T, D>`; Mojo `OwnedPointer`; Austral linear `Pointer[T]`; Cyclone unique pointers | A type that owns one allocation | This RFC. Rust's `Box` moves out through `*b` because the compiler knows it; C++'s can be null and is null after a move; Rust's allocator parameter (`Box<T, A>`) has been unstable for years |
| **Implicit heap** | Java, Go, OCaml, Haskell; Koka and Lean with reference counting | User values live behind a pointer the program does not see; recursive types are free | Today's interpreter works this way. Koka's Perceus reuses an allocation whose count is one, which gives ownership-like speed without ownership types |
| **Value semantics** | Swift, Hylo | Values are copied on write from shared storage; recursive enums are `indirect`; Swift 5.9 adds non-copyable types but no owning pointer | Section 7 option B; section 6 option D |
| **Explicit allocators** | Zig, C, Odin | `allocator.create(T)` returns a raw pointer that the program frees; nothing checks ownership | RFC-0143's allocators, for handles other than the global heap |

**Nim** is the closest warning. It added an `owned ref`, a unique owning reference beside ordinary references, in 2019 and
removed it in favour of reference counting with a cycle collector (ARC and ORC), finding two kinds of reference too much
for users. Metel already has affine values and borrowed references, so a `Box` adds no new kind of reference: it is an
owner, like a struct field, not a second reference.

---

The allocator parameter's prior art, where it goes past shipped precedent, moved with it to RFC-0143 section 9.4.

---

## Interactions

- **metel-core#2116 (Memory model settlement).** This RFC gives the single-owner case of the refused `@a T` a
  replacement. It does not solve owning custody, which stays open.
- **RFC-0143.** Allocators. Its rewrite specifies `Box<T, A>`, `Alloc` and `Dealloc` along its section 9.4 (moved from
  this RFC's section 10.1), in place of a family of handle types, and runtime-length `Box<[T]>` (its section 6.6).
- **RFC-0293, RFC-0113, RFC-0140, RFC-0245.** The allocator parameter's elision and resolution (RFC-0143 section 9.4).
- **RFC-0242.** Library-defined references. A box is not a reference: it owns, and it is never lent by being copied. It
  implements `Deref` and `DerefVar`, and `OwnsTarget` (section 2a) gives it the places that RFC-0242 section 1 defers
  to this RFC ("a `Box` keeps its own places"). `OwnsTarget` is a marker beside `Reborrow` and `CoerceShared`.
- **RFC-0172, RFC-0124, RFC-0277, RFC-0274.** Unsized types and slices (section 6); boxed text is RFC-0277's and
  boxed existentials RFC-0274's.
- **RFC-0089.** The computed class (section 1) and `Discard` (sections 2 and 3).
- **RFC-0074 (Rc and Arc), RFC-0290 (shared mutation).** Shared owners give `Deref` only (RFC-0242) and do not implement
  `OwnsTarget`: their target is shared, not owned alone.
- **RFC-0080.** `Send` and `Sync`.
- **RFC-0137.** Partial moves, which moving out through `*b` uses and section 3 extends to nested places.
- **RFC-0110.** The dereference operator and selector auto-dereference, which section 2 extends to boxes.
- **RFC-0122, RFC-0067 (borrowing).** A box is an owner, so it may be stored in fields and returned at every step of the
  rollout (RFC-0067 section 10); `Box<&T>` is a stored reference, rejected by the first checker, B1, and ordinary at B2. Places under `*b` are places of `b` (section 2a), and
  dropping a box uses only what dropping its value uses (RFC-0122 section 2, metel-core#2573).
- **RFC-0283, spec `ownership/drop.md`.** Drop and unwinding (section 4); the unwinding cleanup enters with RFC-0283.
- **RFC-0249.** Language items (section 10).
- **RFC-0241.** The primitive `own T` in Metel-Core (section 11).
- **Runtime value semantics (#277).** Moving a box moves a pointer. A runtime that copies values on a move copies the
  pointer, not the value.

## Alternatives considered

1. **A sigil, `@T` (RFC-0028).** Shorter. The sigil attempts were refused, `@` is the attribute sigil (RFC-0095), and a
   sigil adds a type former where a std type is enough.
2. **No moving out through `*b`.** Only `Box::into_inner`. It avoided a rule for one type, but with `OwnsTarget` moving
   out is the partial-move rule, so the restriction would only cost programs (chosen against 2026-12-23).
3. **Indirection chosen by the implementation.** Recursive types stay as they are. Allocations become invisible, and the
   size of a type depends on a choice that no program text shows (section 7, option C).
4. **`Box<T, A>` with an allocator parameter now.** One type for every allocation. It needs origins, elision of type
   parameters and the allocator mechanism first; since `Box<T>` is the elided form, adding `A` later breaks nothing
   (RFC-0143 section 9.4).
5. **No owning pointer; only `List` and `Rc`.** A one-element `List` or an `Rc` with one owner can stand in for a box. Both
   cost more, neither says "exactly one owner of one value", and neither can be Core's primitive.
6. **A nullable box, as C++'s `unique_ptr`.** One type covers "maybe absent". Every use has to consider null, a moved-from
   box needs a state, and `Option<Box<T>>` already says the same at no cost (section 9).
7. **Reference counting with reuse, as Koka and Lean.** No ownership types and no box: every heap value is counted, and a
   value counted once is changed in place. It is a different language model, not an alternative to this RFC alone; Metel
   chose affine ownership with checked borrows.
8. **Generational references, as Vale.** Owning references plus non-owning references that are checked when used, at run
   time. It replaces the borrow checker rather than the box.
9. **Allocators passed everywhere, as Zig.** Every allocation names its allocator. Honest about cost, and the reason RFC-0143
   exists, but heavy for the common case that this RFC serves.
10. **A family of arena handle types (`ArenaBox<'a, T>`).** Needs no elision rule, but each handle repeats sections 2 to 6
    and their implementations, and generic code is written once per handle type. Set aside 2026-12-15 for the allocator
    parameter (RFC-0143 section 9.4).
11. **Rust's `Box<T, A = Global>`.** A default that means "the global heap" in every position splits generic code, and
    defaults that do not guide inference double every constructor (RFC-0143 section 9.4's table).
12. **`Box` as a built-in lang item, as Rust's.** The checker knows `Box` by name and gives `*b` its places. Simple and
    proven, but a type-name rule; `OwnsTarget` gives the same rules to any std type that implements it.
13. **`Box` through `Deref` only, as `Rc`.** No new aspect, but `node.left` and `node.right` could not be borrowed
    together through a box.
14. **`Box<T>` always affine.** The first draft's rule. It let a linear value be dropped by boxing it, since a box's
    pointer field cannot stand for what it owns; the class is computed from the target instead (section 1, adversarial
    review 2026-12-26).
15. **Boxes only for `Discard` targets.** A `T: Discard` bound on `Box` until linear boxes are designed. Simpler, but a
    bound for `Box` alone, where the computed class is the rule every generic type already follows.

## Open questions

1. ~~Moving out through `*b`.~~ Decided 2026-12-23 (language owner): allowed, as an ordinary partial move through
   `OwnsTarget` (sections 2a and 3); `Box::into_inner` stays.
2. ~~Recursive types.~~ Decided 2026-12-26 (language owner): option A, `Box<Tree>`; `indirect` (option B) may come
   later as a spelling that lowers to a `Box` field (section 7).
3. ~~Owned `dyn A`.~~ Moved to RFC-0274 section 8 (2026-12-26), which chose option B.
4. ~~`Box::new(v)` or `Box(v)`.~~ Decided 2026-12-26 (language owner): `Box::new(v)` now. `Box(v)` comes with the
   constructor aspect, RFC-0114 section 1.2, as `Box`'s custom construction interface, which takes `value: T` and
   allocates; `Box::new` is then retired, so construction has one spelling, and `Box` as a value is the constructor
   (`map(Box)`).
5. ~~Address stability.~~ Decided 2026-12-26 (language owner): guaranteed now (section 9).
6. ~~The name.~~ Decided 2026-12-26 (language owner): `Box`. `Own<T>` beside `&own T` (RFC-0301) would read as the
   same thing, while one owns its storage and the other borrows it.
7. ~~The elided allocator in the result.~~ Moved with section 10.1 to RFC-0143 section 9.4 (2026-12-26).
8. ~~The owning reference `&own(a) T`, RFC-0301.~~ Answered 2026-12-26: `Box` provides one rather than being one,
   through `&own *b` and, by RFC-0301 section 6 option C (the language owner's direction), the `CoerceOwn` conversion;
   arenas keep returning `Box<T, ArenaRef<..>>`. Nothing in this RFC waits for RFC-0301.
9. **Consuming a linear `[T]`.** *(Moved from RFC-0172 open question 7, 2026-12-26.)* A `Box<[T]>` of a linear `T` can
   be made by the unsizing conversion, which keeps the obligation (section 6), but no operation yet ends each of its
   elements, so such a box cannot be ended. Which operation, with the linear release? *Deferred to the Linear types
   milestone (2026-12-26); it does not block acceptance, since the conversion keeps the obligation and the worst case is
   an error where the box would be dropped.*

## Decision

**Outcome:** accepted (2026-12-26, language owner) after two review rounds, with the decisions below; integrated
2026-12-26. Implementation: metel-core#2596.

Decided 2026-12-26 (language owner), with the adversarial review: the class of `Box<T>` is computed from `T`
(section 1); partial moves extend to nested places (section 3); parts owned elsewhere moved to RFC-0143, RFC-0277 and
RFC-0274 (section 6); open questions 2, 4, 5 and 6 as recorded there; open question 8 answered by RFC-0301 option C;
open question 9 deferred to the linear release.

Decided 2026-12-23 (language owner), before acceptance: places through a box come from the `OwnsTarget` marker aspect
(section 2a); moving out through `*b` is allowed as a partial move (section 3); `Box` stays in the Memory model
settlement stage, for sized `T`, with section 6 entering with RFC-0172 and RFC-0274.
