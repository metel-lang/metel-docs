---
id: rfc-0289
title: "Owning Pointer: Box"
date: '2026-12-14'
status: under-review
bucket: core
updated: '2026-12-23'
tracking: 'https://github.com/metel-lang/metel-core/issues/2516'
---

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15). Section 10.1
> revised the same day: the language owner set the allocator direction, `Box<T, A>` with elision meaning "any allocator".
> Its anchor spelling follows RFC-0067 (2026-12-21): `ArenaRef<'a>`, and `ArenaRef<'(arena)>` for a loan of the
> binding `arena`. Open question 8 (2026-12-21) points to RFC-0301, the owning reference `&own(a) T`.

> **Revised (language owner, 2026-12-23).** Checked against the integrated memory model (RFC-0122, RFC-0067, RFC-0242).
> Places through a box come from a general marker aspect, `OwnsTarget` (section 2a), not from `Deref`, which lends the
> whole box. Moving out through `*b` is allowed, as an ordinary partial move (section 3). `Box` stays in the Memory model
> settlement stage, for sized `T`; unsized values (section 6) wait for RFC-0172 and RFC-0274.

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
- `Box::new(value: T) -> Box<T>` allocates, moves `value` into the allocation, and returns its owner.
- A box is never null and always holds an initialized value. There is no empty box.
- `Box<T>` is affine, as any value that owns a resource is. It is never `Copy`.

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
- **Writing.** `*b = v` drops the old value and stores `v` in the same allocation.
- **Selectors auto-dereference.** Field access, field assignment, indexing and method calls reach through a box as they
  reach through a reference (RFC-0110). `b.x` is `(*b).x`.
- **Borrowing.** A borrow of `*b` or of a place inside it is a loan of that place, a place of `b` (section 2a). While it
  lives, `b` cannot be moved, dropped or written as a whole, as for a borrowed field. Places under a box are disjoint in
  the same way as fields: `&var (*b).x` and `&var (*b).y` can be held together.
- **No implicit conversion to a reference.** A `&Box<T>` is not passed where a `&T` is expected; write `&*b`. Whether a
  general conversion through `Deref` exists applies to every type that has one, not to `Box` alone.

### 2a. Owning its target: `OwnsTarget`

`Deref` and `DerefVar` (RFC-0242) cannot give section 2: `deref_var(&var self)` lends the whole box, so through them
`&var b.x` and `&var b.y` conflict, as they do for a guard. A box holds its target the way a struct holds a field, and
says so with a marker aspect the compiler checks, as `Reborrow` is (RFC-0242 section 1a):

```metel
@lang::owns_target aspect OwnsTarget requires DerefVar { }     // in std::lang
extend<T> Box<T>: OwnsTarget;
```

For a value `b` of a type that implements `OwnsTarget`, `*b` is a place of `b`, as a field is:

- **Places.** A place under `*b` is a place of `b` for the borrow checker (RFC-0122 section 1): borrowing it issues a loan
  of that place, without a call to `deref` or `deref_var`, and disjoint places under `*b` are disjoint loans.
- **Moves.** `*b`, and a field under it, can be moved out as a field is (section 3), with the partial-move rules
  (RFC-0137): `b` is partially moved until `*b` is assigned again.
- **Drop.** Dropping `b` drops what of `*b` is still initialized and then releases the storage (section 4).
- **Layout.** The type holds its target through an indirection: its size does not depend on the target's, so the
  recursive-type rule (section 7) counts it as one.
- **Generic code.** Through a bound `T: Deref` or `T: DerefVar` only `deref` and `deref_var` are seen; the place rules
  apply where the type is known to implement `OwnsTarget`.

The aspect promises that the target is storage the value owns alone, is not moved when the value is moved, and is
released only by the value's drop. The compiler cannot check that, so **only the standard library may implement
`OwnsTarget`** (`T0045` elsewhere), and it states the promise for `Box` as a trusted fact. A later RFC may let unsafe code
(RFC-0026) make the same promise for a type over raw storage (RFC-0143), as metel-core#2574 proposes for destructors. The
rule names no type: `Box` gets it by implementing an aspect, and another std owner can do the same.

### 3. Moving out

`*b` is a place of `b` (section 2a), so it moves out as a field does, by the partial-move rules (RFC-0137), with no rule
for `Box`:

```metel
var b := Box::new(Pair(left = String::from("a"), right = String::from("b")));
let l := b.left;          // moves `(*b).left`; `b` is partially moved
let whole := *b;          // error: `(*b).left` was moved out
b.left = String::from("c");
let p := *b;              // moves the whole value out; `b` holds no value
*b = p;                   // `b` is whole again
```

- A partially moved box cannot be used as a whole (moved, passed, returned) until every moved-out place is assigned
  again. A struct residual can be passed at a narrowed type that lists its initialized fields (RFC-0137); a box has no
  such type, since `Box<T>` names a whole `T`, so a partially moved box is passed only once it is whole again.
- Dropping a box whose value was moved out frees the allocation and drops nothing, or only what is still initialized
  (section 4).
- `Box::into_inner(b: Box<T>) -> T` consumes the box, moves the value out and frees the allocation, for use as a function
  value and where a move from `*b` would read less clearly.

A box is never empty when it is used as a whole: the partial-move rules make an emptied box unusable until it is filled,
so section 1's "always holds an initialized value" holds for every box a program can observe.

### 4. Drop

Dropping a box drops its value, which runs the value's `Deinit` (spec `ownership/drop.md`), and then frees the allocation.
If the value's destructor panics, the allocation is still freed when the panic leaves the box's scope (RFC-0283).

`Box<T>` has no `Deinit` that a program can call or replace. When the value, or part of it, was moved out (section 3),
dropping the box drops only what is still initialized and then frees the allocation. For the borrow checker, dropping a
`Box<T>` uses only what dropping its value uses (RFC-0122 section 2, a trusted fact of std's storage types).

**The drop fact this RFC declares** (`spec.ownership.borrow-checking.liveness.legality-4`, added 2026-12-23): dropping a
global-heap `Box<T>` uses what dropping its `T` uses, and no other anchor. After a partial move it is what dropping the
residual of `T` uses, by the dispatch rule for a narrowed residual
(`spec.ownership.drop-dispatch-against-a-narrowed-residual.dynamics-1`): a `Deinit` of `T` whose required fields are
still initialized runs on the residual, and its uses count, anchors of the fields its receiver keeps included, before
those of the fields still initialized. Counting only the remaining fields would miss a guard's destructor that reads
an `&String` it kept while an unrelated field was moved out. The fact is trusted, not checked against a body, and applies whatever `Box`'s fields
are declared as (`liveness.legality-2`, clause 1). A box in another allocator, `Box<T, A>` (section 10.1), has no fact
until RFC-0143 states one (its open question 10, proposed in metel-docs#946); until then it is a type whose destruction is not known.
RFC-0143 section 6.4 (proposed 2026-12-24) replaces this fact with an instance of one rule: `Box<T, A>` holds an
`Owned<T, A>` and has no `deinit`, so it is checked by its field, and the field's drop uses what dropping its `T` uses plus
`A`'s anchors and release row. The residual rule above is unchanged: `*b` is the value `b.target` holds, and after a
partial move the `Owned`'s drop uses and performs what dropping the residual of `T` does (RFC-0143 section 6.4).

### 5. Aspects

- `Box<T>: Clone` where `T: Clone`. `clone` allocates a new box holding a clone of the value.
- Equality, order, hashing and `Display` forward to the value, where `T` has them (RFC-0062, RFC-0168, RFC-0176).
- `Box<T>` has the move-safety and sharing aspects of `T` (RFC-0080 `Send` and `Sync`, once they exist).

### 6. Unsized values

**Not in this stage.** `Box` is specified for sized `T` in the Memory model settlement stage. This section enters with
RFC-0172's unsized types (the Storage contract stage) and RFC-0274's owned existentials, whose section 8 already chose
option B below; what remains is migrating the corpus from owned `dyn A` by value (`dyn-aspect` legality-6).

With RFC-0172, `T` may be unsized: `Box` is declared `Box<T: ~Sized>` and implements `CoerceUnsized` (RFC-0172
section 3a), so its target may be `[T]`, `str` or an existential. RFC-0274 section 8 (2026-12-21) spells an aspect object `Dyn<A>` and makes it
unsized, so option B below is its rule rather than a choice: an owned object is `Box<Dyn<A>>`, and `Box<dyn A>` in this
section reads as that.

| Type | Holds | The box is |
|---|---|---|
| `Box<T>`, `T` sized | one value | one pointer |
| `Box<[T]>` | a run of values, fixed in length once made | a pointer and a length |
| `Box<str>` | an owned text that cannot grow (RFC-0277) | a pointer and a length in bytes |
| `Box<dyn A>` | a value of a type known only to its creator | a pointer and a table of methods |

`Box<[T; N]>` converts to `Box<[T]>`, and `Box<C>` to `Box<dyn A>` where `C` implements `A`, by RFC-0172's general
unsizing conversion, the second in the case RFC-0274 section 9a item 5 adds. The value is not moved.

*(Moved from RFC-0172, 2026-12-26, language owner.)* RFC-0172 states unsizing for `Ref` and `RefVar`; the rules for an
owning pointer to an unsized target are this section's:

- **The contract of `CoerceUnsized`.** `extend<T: ~Sized, A> Box<T, A>: CoerceUnsized;`. The target is `T`, wherever
  it stands among the parameters. The box holds a pointer to the target with its metadata, and may hold other fields,
  such as an allocator handle that makes it wider (section 10.1). The conversion keeps the address and provenance,
  every other argument and field, and the allocation's custody; the box is later released by the same protocol, which
  reads the length or the table it needs from the metadata, a length of zero included. `Rc`, `Arc`, arena boxes and
  raw pointers (RFC-0026) get the same rules by implementing `CoerceUnsized`, each in its own RFC.
- **Construction.** An expected type does not instantiate a sized parameter with an unsized type (RFC-0172 section
  2e): with `Box<[i64]>` expected, `Box::new([1, 2, 3])` infers `T = [i64; 3]` from its argument, and the result then
  converts. `type R<T> := Box<T>` makes `R<[i64]>` an error, since its `T` is sized.
- **Dropping.** Dropping a `Box<[T]>` drops its `len` elements in order, dropping a `Box<Dyn<A>>` runs the destructor
  in the table, and dropping a `Box<str>` drops nothing; then the storage is released (section 4). When dropping one
  element panics, the remaining elements are still dropped, as RFC-0143 section 6.4 states for buffers, and then the
  storage is released.
- **No moves out of elements.** Moving out of an element of a `Box<[T]>`, `let x := (*b)[i]` for `b: Box<[String]>`, is
  an error, as moving out of an array element is (RFC-0137), so its elements are always all initialized. Moving out
  through `*b` (section 3) applies to a sized target only.
- **One pointer deep.** `Option<Box<[i64; 3]>>` does not become `Option<Box<[i64]>>` (RFC-0172 section 5c); a program
  converts the inner value after a `match` or inside a `map`.
- **Obligations.** Unsizing keeps what the value owes. A box with a linear target keeps the obligation: packing a
  linear value into a `Box<Dyn<A>>` needs a linear existential (RFC-0274 section 4), and until an operation that
  consumes each element of a `Box<[T]>` is specified, a `Box<[T; N]>` with a linear `T` does not convert to a
  `Box<[T]>` (open question 9).
- **Programs.** A result of type `[T]` whose slice borrows a local cannot become `&[T]`; RFC-0172 section 6's tool
  reports it, and `Box<[T]>` is one of the two owners it offers, with `List<T>`.

**Owned `dyn A` today.** The spec lets a concrete value become an owned `dyn A` by value (`dyn-aspect` legality-6), which
means an allocation that no program text shows.

| Option | Owned aspect object | For | Against |
|---|---|---|---|
| **A. Keep it** | `dyn A` by value, as now; `Box<dyn A>` is also allowed | No change to programs | Two types for one thing; an allocation that the text does not show |
| **B. Through a box** | `dyn A` is unsized; an owned one is `Box<dyn A>` | One rule for every unsized type; allocation visible; answers RFC-0274 question 7 | Every program that holds an owned `dyn A` changes, mechanically |
| **C. `dyn A` means `Box<dyn A>`** | `dyn A` by value is written short for `Box<dyn A>` | No change to programs; one type | A type name that hides a pointer, unlike any other |
| **D. Inline when small** | `dyn A` by value is a fixed-size container: a value of up to a few words is stored in it, a larger one on the heap (Swift's `any P`) | No change to programs; small values need no allocation | The container's size becomes a language promise; whether a value allocates depends on its size, which the text does not show |

Proposed: B. The change to existing programs is mechanical (wrap the value in `Box::new`), and the corpus can be migrated
by a tool. D is the strongest alternative where allocation matters more than visibility, and a library type can provide it
later (an `InlineDyn<A, N>` beside `Box<dyn A>`) without changing B.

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

| Option | `Node { left: Tree, .. }` | For | Against |
|---|---|---|---|
| **A. Rejected** | an error; write `Box<Tree>` | The allocation is visible; one rule for every compiled type | Today's programs with recursive types change |
| **B. Marked** | accepted when the variant or enum is marked, as Swift's `indirect Node` | The allocation is still visible, written once at the declaration instead of in every constructor and pattern | A second spelling of a box, for enums only; the marked payload is not a `Box` that can be moved out or borrowed as one |
| **C. Automatic** | the compiler inserts the indirection | No change to programs | An allocation nobody wrote; the size of a type depends on a hidden choice |

Proposed: A, with B a close second. A keeps one mechanism; B reads better in programs that build and match trees, which is
most programs with recursive types. B can be added later on top of A, as a spelling that lowers to a `Box` field, so
choosing A first loses nothing. The interpreter accepts recursive types today, so either is a change, and the fixture
corpus has to be searched for them before the rule lands.

### 8. Running out of memory

`Box::new` panics when the allocation fails, as `List` growth does. A fallible form that returns a `Result` belongs with
allocators (RFC-0143), together with boxes in a storage other than the global heap.

### 9. Representation

- A box of a sized type is one pointer, never null and aligned for `T`. A box of an unsized type is a pointer and the
  metadata of section 6.
- `Option<Box<T>>` has the size of `Box<T>`: `None` uses the null value that a box never has.
- The address of the value does not change while the box is moved. A program cannot observe this until raw pointers
  exist (RFC-0026), and it is what owning custody (metel-core#2116) and C interop (RFC-0027) need.

These are guarantees, not hints. The general layout rules that they belong to have no RFC yet.

### 10. Built in or library

`Box` is a language item of `std::core` (RFC-0249). The rules above are what the language guarantees about it.

- **No type-name rules in the checker.** Every rule here is a general mechanism that `Box` uses: places, moves and
  layout through `OwnsTarget` (section 2a), dereference through `Deref` and `DerefVar` (RFC-0242), the unsizing
  conversion (RFC-0172), and the recursive-type rule, which counts `Box` as an indirection because it implements
  `OwnsTarget`, not because of its name. Another std type that implements the same aspects gets the same behaviour.
- **Implementation.** Std implements `Box` over raw storage once raw storage (RFC-0143) and unsafe code (RFC-0026) exist.
  Until then the implementation provides it natively, as it provides `List` today.
- **The global heap only, for now.** `Box<T>` allocates on the global heap. Boxes in an arena or a custom allocator come
  later, as an allocator parameter of `Box` that RFC-0143's rewrite specifies (section 10.1).

#### 10.1 The allocator parameter: direction

> **Direction set 2026-12-15 (language owner).** `Box<T>` is specified here for the global heap. The allocator parameter
> below is the planned extension. It is not part of this RFC's acceptance, but this RFC must not rule it out. RFC-0143's
> rewrite specifies it, and it replaces that RFC's family of handle types (`ArenaBox`, `Unique<T, Block, @s>`).

The extension is `Box<T, A>`. **`Box<T>` as specified above is the elided form of `Box<T, A>`**, so adding the parameter
breaks no program. The design avoids the problems that have kept Rust's `Box<T, A>` and `Vec<T, A>` unstable since 2016:

| Rust's problem | Cause | Metel's answer |
|---|---|---|
| Generic code splits: `fn f<T>(b: Box<T>)` takes only `Box<T, Global>`, and libraries rarely add `A` | A default type parameter means "the default" in every position | Elision means "any allocator" in parameters (rule 3) |
| `new` and `new_in` for every constructor | Defaults never guide inference | The constructing allocator is resolved from scope (rule 4) |
| A box of a borrowed arena (`Box<T, &Bump>`) is two words and carries a lifetime; the compiler's assumption that a box is one pointer broke | The box stores the whole allocator, because drop needs it | Only the free capability is stored, and for the global heap and arenas it is zero-sized (rule 2) |
| `try_new`, `try_reserve` and the rest beside every allocating function | Failure is a property of each call | Failure is decided where the allocator is installed (rule 5) |
| An unsafe `Allocator` trait whose promises (memory valid while the allocator is moved, `leak` with a borrowed allocator) each needed a soundness argument | Validity of allocations is not a type | Validity is an origin; the borrow rule enforces it (rule 6) |
| A proposal that grew to inline storage ("Storage") | One type asked to cover every placement | `Box` stays a heap pointer (rule 7) |

**1. The anchor goes inside `A`.** An arena's allocator type is a zero-sized `ArenaRef<'a>` whose anchor is a shared
borrow of the arena (RFC-0067): a loan, which keeps the arena from being reset or dropped while the box lives. An arena
whose boxes must also be told apart from another arena's adds its brand, an identity that holds no loan (RFC-0291,
RFC-0242 section 4). `Box` has no anchor slot of its own: a separate one would give every global-heap box an unused slot,
and `A` holds an anchor the way any type holding a reference does.

**2. Allocating and freeing are separate, and only freeing is stored.** A destructor runs with no context to read
(section 4), so a box stores what it needs to free its allocation, and nothing else:

```metel
pub aspect Dealloc {                     // what a box stores: its allocation's free
    fun dealloc(&self, block: RawBlock);
}
pub aspect Alloc {                       // what constructs a box; resolved from scope (rule 4)
    type Free: Dealloc;
    fun alloc(&var self, layout: Layout) -> RawBlock;
    fun free_handle(&self) -> Self::Free;
}
```

`Global` and `ArenaRef<'a>` are zero-sized, and an arena's `dealloc` does nothing until the arena is reset. Both boxes are
one pointer. Only an allocator that frees each object through a handle (a pool, a slab) makes its boxes wider, and its
type says so. That a struct of one pointer and zero-sized fields is one pointer is a general layout rule (#2515), not a
rule for `Box`. The aspect declarations are illustrative; RFC-0143 owns them.

**3. Elision means "any allocator", following origin elision.** In a signature, a `Box<T>` with `A` left out is:

| Where | Meaning |
|---|---|
| a parameter | a fresh inferred parameter `A`, determined by the argument (RFC-0293) |
| the result, and an `effects` clause | the receiver's allocator, when the function has a receiver whose type has one; otherwise the input's allocator type when every input `Box` and allocator parameter has the same one; the global heap when no input has one; an error asking for `A` when inputs have different allocator types |
| a field, a type definition | the global heap |
| a `let` annotation | inferred from the initializer, or from the first assignment when there is none, as every unwritten part of a body's types is |
| an impl header, `extend<T> Box<T>` | every `A` |

So `fun len<T>(b: &Box<List<T>>) -> u64` accepts a box from any allocator with no annotation, and std does not repeat
`A: Dealloc` on every impl. The cost is more instantiations of generic code, which Metel already accepts for types.
**Decided 2026-12-24 (language owner), following anchor elision where an allocator allows it:**

- **An `effects` clause is an output, like the result** (with RFC-0305 open question 7): an elided allocator written in
  a function's `effects` clause, as in `effects .{ Box<Guard<'d>>::Effects }`, follows the result rule.
- **The receiver decides a method's result**, as RFC-0067 rule 3 decides its anchors.
  `fun take_from(&var self, other: List<T>) -> List<T>` returns `self`'s allocator. A wrong choice is a type error in
  the body, never a released loan, so the rule is always safe.
- **A `let` annotation infers its allocator**, as RFC-0067 rule 1 infers every anchor in a body.
  `let b: Box<i64> := bump(Box::new_in(1, &arena))` is an arena box. A field and a `let` then read `Box<i64>`
  differently, as they already do for anchors (RFC-0067 rules 4 and 1).
- **Two differences stay, on purpose.**
  - **No union:** when the inputs have distinct allocator types and there is no receiver, an elided result allocator
    is an error. Inputs that share one written `A`, as in `fun keep<A: Dealloc>(a: Box<i64, A>, b: Box<i64, A>) -> Box<i64>`,
    give the result that `A`. RFC-0067 rule 3a takes
    the union of anchors for an existential, but an allocator is one type, and two types have no union.
  - **Instantiation:** an elided allocator is a type parameter, so generic code is instantiated for each allocator,
    while an elided anchor is erased. Merging identical instantiations, which the zero-sized global-heap and arena
    capabilities make common, is the implementation's concern.
- **Each parameter's elided allocator is its own.** `fun both(a: Box<i64>, b: Box<i64>) -> Box<i64>` is an error that
  asks for one `A` to be written for both.
Elision of type parameters is new: RFC-0293 needs to state it, and RFC-0067 states the same rules for anchors (its
section 7; the global heap in a field is its rule 4, an allocator that borrows from nothing), and RFC-0248's default
parameter *values* are a different feature.

**4. The constructing allocator is resolved from scope.** `Box::new(v)` takes its `A: Alloc` as a resolved parameter
(RFC-0293 section 6): the one installed allocator in scope whose type fits, or the global heap when none is installed.
Opening an arena installs it:

```metel
Arena::with(|arena| {                         // installs `ArenaRef<'(arena)>` for this scope
    let root := Box::new(Node(value = 1));    // Box<Node, ArenaRef<'(arena)>>
    walk(&root);                              // `walk` takes any `Box<Node>` (rule 3)
});
```

Resolution is by type, never by depth. Brands make two arenas two types, so an expected type that names one, such as
`Box<Node, ArenaRef<'(outer)>>`, chooses it. When two installed allocators fit and nothing names one, as for `Box::new(v)`
inside two nested `Arena::with` scopes, the call is an error that lists both, and the program names the allocator in the
expected type or passes it explicitly. The innermost allocator does not win: an arena scope added around existing code
would silently change where every allocation inside it goes (RFC-0113, which records that the refused RFC-0065 tried
that rule and reverted it). The mechanism is RFC-0113's context parameters or an effect handler (RFC-0140, RFC-0245); it should be decided together with
effects, so that where memory comes from has one mechanism.

**5. Running out of memory is decided where the allocator is installed.** The installed allocator chooses what a failed
allocation does: panic (the global heap's default, section 8), abort, or end the installing scope with an error, which a
`try` block turns into a `Result` for the whole computation. There are no `try_` forms of allocating functions. This
needs the effect design to let an allocator end a scope.

**6. Validity is an origin.** Resetting or dropping an arena needs `&var arena`, which by the ordinary borrow rule ends
every `ArenaRef<'(arena)>` anchor. No box outlives its arena or survives a reset, and `Box::leak` returns a reference bounded by
`A`'s origin. Forgetting an arena box is harmless, since its free does nothing. This is the argument RFC-0139's
garbage-collected arenas use.

**7. `Box` stays a heap pointer.** Inline storage (a small box held in place, owned `dyn A` inline when small, section 6
option D) is a type of its own over RFC-0143's storage, not a parameter of `Box`.

What this needs before it can be specified:

- anchors (RFC-0067, #2557), for `ArenaRef<'a>`;
- elision of type parameters in RFC-0293's terms (rule 3);
- allocation as an effect or as resolved parameters, decided with effects (rules 4 and 5);
- RFC-0143's rewrite, for `Alloc`, `Dealloc` and the allocator families.

### 11. In Metel-Core


Core has a primitive owning pointer, written `own T` here, and `Box<T>` lowers to it. Core's rules for `own T`:

- allocate and initialize in one step, and free after the value is dropped or moved out
- a place `*p` that projects like a field
- ownership of the allocation transfers with the pointer, and the pointer is never duplicated

This is λRust's `own` type, and it gives the formal model (RFC-0241 sections 5.5 to 5.7) heap ownership before raw
storage and unsafe code are modelled. Library handles over raw storage are proved sound later, as trusted abstractions
(RFC-0241 section 5.4).

### 12. Order

1. Accept this RFC with RFC-0172's unsized types, or with section 6 limited to sized `T` if RFC-0172 is not ready.
2. Write the spec chapter for `Box` and the recursive-type rule in `ownership/` and `types/`.
3. Rewrite the single-owner uses of `@a T` in RFC-0067, 0076, 0113, 0122, 0124, 0139 and 0172 as `Box<T>` (metel-core#2116).
4. Implementation follows the rewrite (Core representation, then Ownership-explicit core). The current interpreter needs
   no change to keep running programs, since it already puts every value on the heap.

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

**Where section 10.1 goes past shipped precedent.** No language ships an allocator parameter that is also an anchor, with
elision making it generic. Rust's `Box<T, A = Global>` (`allocator_api`) has been unstable since 2016, for the reasons in
section 10.1's table; Rust's arena boxes (`bumpalo`'s `Box<'a, T>`, `typed-arena`) are a separate handle type per arena,
the option set aside in alternative 10; Zig and Odin pass or install allocators but check no ownership. Each answer in
section 10.1's table is untested in any language, and review should test them before they are specified:

- **Elision as "any allocator".** That generic code over a left-out `A` does not split, that its extra instantiations are
  acceptable, and that a result's left-out `A` is always determined: the one input allocator, or an error when inputs
have different allocator types (`fun choose(a: Box<i64>, b: Box<i64>) -> Box<i64>` with two generic allocators asks for
`A` to be written). RFC-0067 section 7 rule 3 is the analogous rule for anchors; it chooses origins, not allocator types.
- **The anchor inside `A`.** That an `ArenaRef<'a>` holding the arena's borrow gives the same guarantees as a box with its
  own anchor slot: no box outlives a reset, and a branded arena's boxes are never mixed with another's (RFC-0242
  section 4).
- **Storing only the free capability.** That one pointer is enough for the global heap and arenas, and that the layout
  rule behind it (#2515) holds for every zero-sized allocator.
- **Allocators resolved from scope.** That the mechanism (RFC-0113, RFC-0140, RFC-0245) resolves the constructing
  allocator without ambiguity, and that failure handled where an allocator is installed (rule 5) composes with effects.

---

## Interactions

- **metel-core#2116 (Memory model settlement).** This RFC gives the single-owner case of the refused `@a T` a
  replacement. It does not solve owning custody, which stays open.
- **RFC-0143.** Allocators. Its rewrite specifies `Box<T, A>`, `Alloc` and `Dealloc` along section 10.1, in place of a
  family of handle types.
- **RFC-0293.** Elided `A` in a parameter is an inferred parameter; the constructing allocator is a resolved one
  (section 10.1, rules 3 and 4).
- **RFC-0113, RFC-0140, RFC-0245.** Context parameters or an effect handler supply the allocator at construction, never
  at drop; allocation failure is handled where the allocator is installed (section 10.1, rules 4 and 5).
- **Defaulted type parameters** (no RFC). Needed before `Box` can take an allocator parameter compatibly.
- **RFC-0242.** Library-defined references. A box is not a reference: it owns, and it is never lent by being copied. It
  implements `Deref` and `DerefVar`, and `OwnsTarget` (section 2a) gives it the places that RFC-0242 section 1 defers
  to this RFC ("a `Box` keeps its own places"). `OwnsTarget` is a marker beside `Reborrow` and `CoerceShared`.
- **RFC-0172, RFC-0124, RFC-0277, RFC-0274.** Unsized types, slices, text and existentials (section 6).
- **RFC-0074 (Rc and Arc), RFC-0290 (shared mutation).** Shared owners give `Deref` only (RFC-0242) and do not implement
  `OwnsTarget`: their target is shared, not owned alone.
- **RFC-0080.** `Send` and `Sync`.
- **RFC-0137.** Partial moves, which moving out through `*b` uses (section 3).
- **RFC-0110.** The dereference operator and selector auto-dereference, which section 2 extends to boxes.
- **RFC-0122, RFC-0067 (borrowing).** A box is an owner, so it may be stored in fields and returned at every step of the
  rollout (RFC-0067 section 10); `Box<&T>` is a stored reference, rejected by the first checker, B1, and ordinary at B2. Places under `*b` are places of `b` (section 2a), and
  dropping a box uses only what dropping its value uses (RFC-0122 section 2, metel-core#2573).
- **RFC-0283, spec `ownership/drop.md`.** Drop and unwinding (section 4).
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
   (section 10.1).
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
    and their implementations, and generic code is written once per handle type. Set aside 2026-12-15 for section 10.1.
11. **Rust's `Box<T, A = Global>`.** A default that means "the global heap" in every position splits generic code, and
    defaults that do not guide inference double every constructor (section 10.1's table).
12. **`Box` as a built-in lang item, as Rust's.** The checker knows `Box` by name and gives `*b` its places. Simple and
    proven, but a type-name rule; `OwnsTarget` gives the same rules to any std type that implements it.
13. **`Box` through `Deref` only, as `Rc`.** No new aspect, but `node.left` and `node.right` could not be borrowed
    together through a box.

## Open questions

1. ~~Moving out through `*b`.~~ Decided 2026-12-23 (language owner): allowed, as an ordinary partial move through
   `OwnsTarget` (sections 2a and 3); `Box::into_inner` stays.
2. Recursive types (section 7): the proposed option A, or B (`indirect`) now rather than later?
3. Owned `dyn A` (section 6): option B, chosen by RFC-0274 section 8. Open: how the corpus is migrated, with RFC-0172 and
   RFC-0274.
4. Is `Box::new(v)` the only form, or does construction syntax (RFC-0100) give `Box(v)`?
5. Should the address-stability guarantee of section 9 be made now, or wait for raw pointers and custody?
6. Is the name `Box` right, or does `Own<T>` match Core's `own T` better?
7. Section 10.1, rule 3: in the result position, does an elided `A` tie to an input's `A` (proposed), or always mean the
   global heap?
8. **The owning reference `&own(a) T`, RFC-0301.** `Box` would provide one (`&own *b`) rather than be one. It bears on
   open question 1 (moving out through `*b` by a general rule), open question 6 (an `&own` in the language favours the
   name `Box`) and section 10.1 (whether arena allocation returns `&own(arena) T`, RFC-0301 section 6).
9. **Consuming a linear `[T]`.** *(Moved from RFC-0172 open question 7, 2026-12-26.)* Section 6 rejects owning
   unsizing of linear elements until an operation that ends each element of a `Box<[T]>` is specified.

## Decision

**Outcome:** *(pending)*

Decided 2026-12-23 (language owner), before acceptance: places through a box come from the `OwnsTarget` marker aspect
(section 2a); moving out through `*b` is allowed as a partial move (section 3); `Box` stays in the Memory model
settlement stage, for sized `T`, with section 6 entering with RFC-0172 and RFC-0274.
