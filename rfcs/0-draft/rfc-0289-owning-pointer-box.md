---
id: rfc-0289
title: "Owning Pointer: Box"
date: '2026-12-14'
status: draft
bucket: core
---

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
3. **Seven drafts rest on the refused `@a T`.** RFC-0067, 0076, 0113, 0122, 0124, 0139 and 0172 use it, most often for
   "one owned value in one allocation". They need something to be rewritten against.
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

- **Reading.** Reading `*b` as a value copies it, so it needs `T: Copy`, as reading `*r` does.
- **Writing.** `*b = v` drops the old value and stores `v` in the same allocation.
- **Selectors auto-dereference.** Field access, field assignment, indexing and method calls reach through a box as they
  reach through a reference (RFC-0110). `b.x` is `(*b).x`.
- **Borrowing.** A borrow of `*b` or of a place inside it borrows `b`. While it lives, `b` cannot be moved, dropped or
  written, as for a borrowed field. Places under a box are disjoint in the same way as fields: `&var (*b).x` and
  `&var (*b).y` can be held together.
- **No implicit conversion to a reference.** A `&Box<T>` is not passed where a `&T` is expected; write `&*b`. Whether a
  general conversion through `Deref` exists is RFC-0080's question and applies to every type that has one, not to `Box`
  alone.

### 3. Moving out

`Box::into_inner(b: Box<T>) -> T` consumes the box, moves the value out and frees the allocation without dropping the
value.

Moving out through `*b` is not allowed: `let v := *b` with a `T` that is not `Copy` is the same error as reading `*r`. A
field cannot be moved out of `*b` either. This keeps the move checker free of a rule for one type. Section *Open
questions* 1 records the alternative.

### 4. Drop

Dropping a box drops its value, which runs the value's `Deinit` (spec `ownership/drop.md`), and then frees the allocation.
If the value's destructor panics, the allocation is still freed when the panic leaves the box's scope (RFC-0283).

`Box<T>` has no `Deinit` that a program can call or replace. A partially moved value is never inside a box, by section 3.

### 5. Aspects

- `Box<T>: Clone` where `T: Clone`. `clone` allocates a new box holding a clone of the value.
- Equality, order, hashing and `Display` forward to the value, where `T` has them (RFC-0062, RFC-0168, RFC-0176).
- `Box<T>` has the move-safety and sharing aspects of `T` (RFC-0080 `Send` and `Sync`, once they exist).

### 6. Unsized values

With RFC-0172, `T` may be unsized:

| Type | Holds | The box is |
|---|---|---|
| `Box<T>`, `T` sized | one value | one pointer |
| `Box<[T]>` | a run of values, fixed in length once made | a pointer and a length |
| `Box<str>` | an owned text that cannot grow (RFC-0277) | a pointer and a length in bytes |
| `Box<dyn A>` | a value of a type known only to its creator | a pointer and a table of methods |

`Box<[T; N]>` converts to `Box<[T]>`, and `Box<C>` to `Box<dyn A>` where `C` implements `A`, by RFC-0172's general
unsizing conversion. The value is not moved.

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
(fields, payloads, tuple elements, `[T; N]`). It may contain itself through an indirection: `Box<T>`, `List<T>`, or a
type that holds one of them, such as `Option<Box<T>>`.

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

- **No type-name rules in the checker.** Every rule here is either the rule for references (RFC-0110, sections 2 and 3)
  or a general mechanism that `Box` uses: selector auto-dereference through `Deref` and `DerefMut` (RFC-0080), the
  unsizing conversion (RFC-0172), and the recursive-type rule, which counts `Box` as an indirection because it holds a
  pointer, not because of its name. Another type with the same aspects gets the same behaviour.
- **Implementation.** Std implements `Box` over raw storage once raw storage (RFC-0143) and unsafe code (RFC-0026) exist.
  Until then the implementation provides it natively, as it provides `List` today.
- **Other handles are other types.** Typed allocation in an arena or a custom allocator gives its own handle types
  (RFC-0143), not `Box<T, A>`. `Box` always means the global heap.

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

---

## Interactions

- **metel-core#2116 (Memory model settlement).** This RFC gives the single-owner case of the refused `@a T` a
  replacement. It does not solve owning custody, which stays open.
- **RFC-0143.** Allocators and typed handles. `Box` is the global-heap case; arena boxes and allocator handles are its
  siblings, not its parameters.
- **RFC-0242.** Library-defined references. A box is not a reference: it owns, and it is never lent by being copied.
- **RFC-0172, RFC-0124, RFC-0277, RFC-0274.** Unsized types, slices, text and existentials (section 6).
- **RFC-0074 (Rc and Arc), RFC-0281 (Cell).** Shared owners and shared mutation use the same place and selector rules
  through `Deref`.
- **RFC-0080.** `Deref`, `DerefMut`, `Send`, `Sync`.
- **RFC-0110.** The dereference operator and selector auto-dereference, which section 2 extends to boxes.
- **RFC-0122, RFC-0067 (borrowing, B0).** A box is an owner, so it may be stored in fields and returned under B0.
  `Box<&T>` is a stored reference and is rejected under B0 like any other.
- **RFC-0283, spec `ownership/drop.md`.** Drop and unwinding (section 4).
- **RFC-0249.** Language items (section 10).
- **RFC-0241.** The primitive `own T` in Metel-Core (section 11).
- **Runtime value semantics (#277).** Moving a box moves a pointer. A runtime that copies values on a move copies the
  pointer, not the value.

## Alternatives considered

1. **A sigil, `@T` (RFC-0028).** Shorter. The sigil attempts were refused, `@` is a candidate for the attribute syntax
   that RFC-0095 has not settled, and a sigil adds a type former where a std type is enough.
2. **Moving out through `*b`, as in Rust.** Convenient. It needs the move checker to track a box's value as a separate
   place with its own state, which is a rule for one type (section 3 and Open question 1).
3. **Indirection chosen by the implementation.** Recursive types stay as they are. Allocations become invisible, and the
   size of a type depends on a choice that no program text shows (section 7, option C).
4. **`Box<T, A>` with an allocator parameter.** One type for every allocation. It brings allocator identity back into
   every box, which is what dropping `@s` was meant to avoid.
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

## Open questions

1. Moving out through `*b` (alternative 2): is `Box::into_inner` enough, or do pattern matching and `let v := *b` need it?
2. Recursive types (section 7): the proposed option A, or B (`indirect`) now rather than later?
3. Owned `dyn A` (section 6): the proposed option B, or D (inline when small), and how the corpus is migrated?
4. Is `Box::new(v)` the only form, or does construction syntax (RFC-0100) give `Box(v)`?
5. Should the address-stability guarantee of section 9 be made now, or wait for raw pointers and custody?
6. Is the name `Box` right, or does `Own<T>` match Core's `own T` better?

## Decision

**Outcome:** *(pending)*
