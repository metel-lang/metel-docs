---
id: rfc-0124
title: "Sequence Types: Fixed Arrays, Slices, and the Growable List"
date: '2026-07-25'
coverage:
  "1": { spec: "spec.types.arrays.legality-1" }
  "2": { spec: "spec.types.list-storage.dynamics-1", deferred: [{ ref: "rfc-0132", what: "`List::from_array`, which needs a comptime `N`" }] }
  "3": { spec: "spec.types.sequence-operations.legality-1", deferred: [{ ref: "rfc-0279", what: "indexing that cannot fail, through branded and proved positions, and the `panicking_index` lint (metel-core#2605)" }] }
  "3a": { spec: "spec.types.indexing.legality-1" }
  "3b": { spec: "spec.ownership.dereference.deref-and-derefvar.legality-2" }
  "3c": { spec: "spec.types.text.lengths-and-positions.legality-2" }
  "4": { spec: "spec.types.list-storage.legality-1", deferred: [{ ref: "rfc-0143", what: "`List<T, A>` in another allocator, and what dropping its buffer uses" }] }
  "5": { kind: untestable, reason: "Section 5 is the list of changes to the spec, the implementation (metel-core#2606) and programs." }
  "6": { kind: untestable, reason: "Section 6 is prior art." }
  "7": { kind: untestable, reason: "Section 7 lists the alternatives not taken." }
  "8": { kind: untestable, reason: "Section 8 answers the former open questions by reference to other sections and RFCs." }
status: integrated
updated: '2026-12-28'
tracking: 'https://github.com/metel-lang/metel-core/issues/1292'
bucket: core
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2606'
impl_status: not-started
---

> **Rewritten 2026-12-28 as the storage contract (metel-core#1292).** The earlier text was a list of open questions
> around a design that RFC-0126, RFC-0172, RFC-0289 and RFC-0277 have since settled; section 8 answers each, and the
> History section summarises the record (the full text is in git). Two choices were the language owner's
> (2026-12-28): out-of-bounds indexing keeps panicking, and a total `Index` is deferred to metel-core#2605; lengths
> and indices are `u64` everywhere. Three more followed the same day: one `get` over an index aspect, `SliceIndex`,
> for elements and ranges and for text (section 3a); `List::set` removed; and the base of an index looks through
> `Deref` as a method receiver does (section 3b). Then: `[]` is defined through `SliceIndex` for every type, so text
> gains a range `[]` that panics where `get` returns `None`, amending RFC-0277 section 4a (section 3c); and a
> `panicking_index` lint joins metel-core#2605, so a program can choose never to panic on an index.

> **Revised after the review round (2026-12-28; 3 high, 8 medium, 1 low).** `SliceIndex`'s results are anchored to
> the sequence; `[]` is defined from `get` and `get_var`, with no separate panicking methods, and when its loans start
> is stated (section 3a); the base lookup chooses the implementation and its `Output` together (section 3b); the
> literal rule is a defaulting step over inference variables; growth that moves a list's elements ships only with
> borrow checking across calls (section 5); `from_array` waits for comptime parameters; storage with no allocation,
> `swap`, the removal of `set` and the text changes are stated.

> **Status — accepted (2026-12-28).** Accepted by the language owner after a review round and a confirmation round

> **Status — integrated (2026-12-28).** Integrated into reference/spec: indexing, sequence operations, list storage, text ranges, the index base through Deref and literal defaulting

## Summary

Metel has four ways to hold a run of `T`s. This RFC states what each one is for, how they convert, who owns the
elements, and the operations every sequence offers, and it makes the split final:

| Type | Owns its elements | Length | Storage | Sized |
|---|---|---|---|---|
| `[T; N]` | yes | `N`, part of the type | inline, where the value is | yes |
| `&[T]`, `&var [T]` | no: a shared or exclusive view | fixed when borrowed, in the reference | another value's | the reference is |
| `List<T>` | yes | changes at run time | one buffer in the global heap | yes |
| `Box<[T]>` | yes | fixed when made, in the box | one allocation in the global heap | the box is |

`[T]` itself is unsized (RFC-0172): it is never held by value and appears only behind a pointer. Out-of-bounds `a[i]`
panics, as today, and every sequence gains `get` and `get_var` returning `Option`, generic over an index aspect so
that one name takes an element index or a range. `[]` is that aspect's panicking form, for every sequence and for
text's ranges, and `list[i]` indexes a list. Lengths and indices are `u64`.

## Motivation

The spec says of the split that it "reflects the current design" and "is not considered final" (GAP-TYPES-002), and
nothing tracks the gap. Since RFC-0172 and RFC-0289 were integrated, every part of the split has a rule; what is left
is to state the contract as one, close the gap, and fix three inconsistencies the integrated text carries:

- An index is a `u64`, but `len()` returns `i64`, and `List::get` and `List::set` take an `i64`, so `a[a.len() - 1]`
  needs a cast. Text's `len()` is `u64` (RFC-0277).
- `List::get` returns `Option<T>`, which moves or copies the element out of the list: wrong for a `List<String>`.
  (`List::from` already takes a `&[T]` in the integrated list chapter; the interpreter's by-value form is the Pending
  state of metel-core#2594.)
- `List::set` exists, the spec says, "because index assignment through an immutable `[T]` is not allowed". With
  `&var [T]` (RFC-0172) it is allowed, so `set` is a second spelling of an assignment.

## 1. The roles

**`[T; N]` is an inline, fixed-size array.** It owns its `N` elements and is stored where the value is: in a local,
a field, another array or a box. Its length is part of its type, a constant expression of type `u64` (integrated).
It is `Copy` when `T` is, by `extend<T: Copy, comptime N: u64> [T; N]: Copy;` once RFC-0132's comptime parameters are
integrated (metel-core#726); until then the compiler's rule for it stands (#263). It is `Clone` when `T` is, and
dropping it drops its elements in index order.

> **Note (2026-12-29).** RFC-0312 (integrated 2026-12-29), which takes RFC-0132's length parameters, grants array `Copy` and `Clone`
> in a declaration instead of an `extend`, which `Copy` forbids: `[T; N]` is the lang item `Array<T, N>`, declared
> `derives Clone(_T), Copy(_T)`. RFC-0311 (draft) would add `Eq(_T)` and `Structural(_T)`.

**`[T]` is a run of `T`s whose length is not part of its type.** It is unsized (RFC-0172): it is never held by value,
and a pointer to it carries the length as its metadata, a `u64`.

**`&[T]` and `&var [T]` are views.** A slice borrows the storage of a `[T; N]`, a `List<T>`, a `Box<[T]>` or another
slice, and is checked as every reference is (RFC-0122, RFC-0067): `&[T]` is shared and `Copy`, `&var [T]` exclusive.
Its length is fixed when it is made. Through a `&var [T]` an element may be assigned when `T: Discard` (integrated),
but the slice cannot grow or shrink: growth is `List<T>`'s.

**`List<T>` is the owning, growable sequence.** It owns its elements, in one contiguous buffer in the global heap
(section 4). It is not `Copy`; it is `Clone` when `T` is. It implements `Deref<Target = [T]>` and
`DerefVar` (integrated for `Deref`), so `&*list` is a `&[T]` and `&var *list` a `&var [T]`, and every slice operation
applies to a list through them.

**`Box<[T]>` is an owning, fixed-length heap sequence** (RFC-0289 section 6): a list that no longer grows, without
a capacity to carry, or an array whose length is known only at run time.

`String`, `str` and `text_os` are the text counterparts (RFC-0277), with their own rules for positions.

## 2. Conversions

| From | To | How |
|---|---|---|
| `&[T; N]`, `&var [T; N]` | `&[T]`, `&var [T]` | implicit, the unsizing conversion (integrated) |
| `Box<[T; N]>` | `Box<[T]>` | implicit, `CoerceUnsized` (integrated) |
| `&List<T>`, `&var List<T>` | `&[T]`, `&var [T]` | `&*list` and `&var *list`, `list.as_slice()`, or the conversion through `Deref` where a `&[T]` is expected (integrated) |
| `&[T]` | `List<T>` | `List::from(s)`, cloning each element; needs `T: Clone` |
| `[T; N]` | `List<T>` | `List::from_array(a)`, moving the elements; new, once comptime parameters exist (metel-core#726) |
| `List<T>` | `Box<[T]>` | `list.into_boxed_slice()`, keeping the allocation when the buffer is exactly full and moving the elements to one of exact size otherwise; new |
| `Box<[T]>` | `List<T>` | `b.into_list()`, keeping the allocation, when there is one, as a list whose capacity is its length; new |

Nothing else converts. In particular a `&[T]` does not convert to a `&[T; N]` (a checked `as_array` is a later
library addition), a `List<T>` does not convert to a `[T]` value, which has none, and no conversion copies elements
implicitly. `List::from` took a `[T]` by value and "copied" its elements; with unsized `[T]` it takes a `&[T]` and
clones, which for a `Copy` element is a copy; `List::from(&a)` is the cloning path from an array, and
`List::from_array(a)` the moving one. `from_array` needs a comptime `N` inferred from its argument and a consuming
native operation, since array elements may not be moved out one by one (`partial-moves`); it is specified with
RFC-0132's parameters (metel-core#726) and is not part of the first implementation.

## 3. Operations

Every sequence offers the same core, on `[T]` through any pointer to it and on `[T; N]` directly. `get(i)` with a
`u64` gives a `&T` and `get(a..b)` a `&[T]` (section 3a). `List<T>` and
`Box<[T]>` reach the methods through their target, since method lookup follows the `Deref` chain (integrated):
`list.get(0)` is `[T]`'s `get`.

| Operation | Signature | Out of range |
|---|---|---|
| index | `a[i]`, `i: u64`, a place | panics |
| range | `&(*s)[i..j]`, `&var (*s)[i..j]`, a place of type `[T]` | panics unless `i <= j <= len` |
| `len` | `(&self) -> u64` | |
| `is_empty` | `(&self) -> boolean` | |
| `get` | `<I: SliceIndex<[T]>>(&self, i: I) -> Option<&I::Output>` | `None` |
| `get_var` | `<I: SliceIndex<[T]>>(&var self, i: I) -> Option<&var I::Output>` | `None` |
| `split_at` | `(&self, i: u64) -> Option<(&[T], &[T])>` | `None` when `i > len` |
| `split_at_var` | `(&var self, i: u64) -> Option<(&var [T], &var [T])>` | `None` when `i > len` |
| `replace` | `(&var self, i: u64, value: T) -> Option<T>`, `T: Discard` | `None`, and `value` is dropped |
| `swap` | `(&var self, i: u64, j: u64)` | panics if either is out of range, before moving anything; `i == j` changes nothing |

- **Indexing keeps its panic** *(language owner, 2026-12-28)*. `a[i]` out of bounds panics on arrays, slices, lists
  and boxes, as the integrated spec states, and `get` is the form that cannot fail. Text gets the same rule for
  ranges (section 3c). Indexing that cannot fail, through a literal on a `[T; N]`, a branded position or a proved
  index, and the `panicking_index` lint, are designed on metel-core#2605. Nothing here rules it out: a total form can
  be added beside `a[i]`.
- **`split_at_var`** answers the question this RFC carried since 2026-10-01: one exclusive slice splits into two
  that do not overlap, each borrowing the receiver, so divide-and-conquer over one list needs no copy. Like the text
  operations that return a reference, it is trusted std code until anchors are checked across calls (metel-core#848).
- **Moving an element out by index** is not allowed for a `T` that is not `Copy`, as for any place behind a
  reference. `replace`, `swap` and, on a list, `pop` move elements; more (`remove`, `insert`, `retain`) is library growth.
- **A list is indexed as `list[i]`**, and a box as `b[i]`, by section 3b's rule for every `Deref` type.
- **Lengths are `u64`** *(language owner, 2026-12-28)*, as indices and text lengths are; `len()` on `[T]`, `[T; N]`
  and `List<T>` changes from `i64`.

### `List<T>`'s own operations

| Operation | Signature |
|---|---|
| `List::new` | `() -> List<T>` |
| `List::from` | `(s: &[T]) -> List<T>`, `T: Clone` |
| `List::from_array` | `<comptime N: u64>(a: [T; N]) -> List<T>` |
| `push` | `(&var self, value: T)` |
| `pop` | `(&var self) -> Option<T>` |
| `as_slice` | `(&self) -> &[T]` |
| `into_boxed_slice` | `(self) -> Box<[T]>` |

`List::set` is removed *(language owner, 2026-12-28)*: `list[i] = v` assigns, and `list.get_var(i)` is the form
that cannot fail. Its checked exchange becomes `replace`, an operation of every sequence *(language owner,
2026-12-28)*: `replace(i, value)` stores `value` at `i` and returns the old element, moved out, or returns `None` out
of range, dropping `value`. That miss is why the method is bounded `T: Discard`, at every call, as the
assignment `b[i] = v` is: whether a call hits is known only when it runs. A sequence of elements that are not
`Discard` exchanges through `swap`. `get` and
`len` move to the common table above, with `get` returning `Option<&T>`. The closure methods (`map`, `filter`,
`fold`, `find`, `concat`) are unchanged by this RFC; their receivers follow the for-in design of metel-core#2455.
`Box<[T]>` gains `into_list(self) -> List<T>`.

## 3a. One `get` for elements, ranges and text, and `[]` from it

*(Language owner, 2026-12-28.)* `get` takes an element index or a range through one aspect, as Rust's `SliceIndex`
does, so the name is the same for every sequence and for text, and `[]` is defined from it, so that it panics exactly
where `get` returns `None`:

```metel
@lang::slice_index
aspect SliceIndex<S: ~Sized> {
    type Output: ~Sized;
    fun get(self, s: &S) -> Option<&(s) Self::Output>;
    fun get_var(self, s: &var S) -> Option<&var(s) Self::Output>;
}
extend<T> u64: SliceIndex<[T]> { type Output = T; .. }           // in range: i < len
extend<T> Range<u64>: SliceIndex<[T]> { type Output = [T]; .. }  // in range: a <= b <= len
extend Range<u64>: SliceIndex<str> { type Output = str; .. }     // and both on character boundaries
```

- **Anchors.** Each result borrows the sequence, `&(s)` and `&var(s)`, never the key: a key may hold references of
  its own (a branded position), and without the annotation the result's anchor would be ambiguous (anchor elision,
  `types/anchors.md`).
- **The methods on the sequence.** `[T]`'s `get<I: SliceIndex<[T]>>(&self, i: I) -> Option<&I::Output>` is
  `i.get(self)`, and `get_var` likewise; `str`'s `get` and `get_var` (RFC-0277) become the same generic methods over
  `SliceIndex<str>`, so `s.get(1..3)` is written as before, and `u64` is not an index of text, as RFC-0277 decided.
  The aspect is found by its lang key, as every std item a rule depends on is.
- **Who implements it.** The implementations for `[T]` and `str` with `u64` and `Range<u64>` are std's. A module may
  implement it for a key type of its own, for std's sequences (`extend<T> MyPos: SliceIndex<[T]>`, a branded
  position) or for its own (`extend MyPos: SliceIndex<MySeq>`). It cannot implement `u64: SliceIndex<MySeq>`, since
  type arguments do not count towards locality (`coherence.md`), so a sequence of its own that wants integer
  indices gets them through `Deref` to a `[T]` (section 3b), and declares its own `get` and `get_var` forwarding to
  the aspect if it wants them without `Deref`.

**`[]` is defined from `get`.** After section 3b has found the base place `b` and the implementation, `b[k]` is
the place reached by `k.get_var(&var b)` when the use is exclusive (an assignment, `&var`, a `var` method, a move
out of a `Copy` element excepted) and by `k.get(&b)` otherwise; where it returns `None` the program panics, and where
it returns `Some(r)` the place is `*r`. So `&b[k]`, `&var b[k]` and `b[k] = v` keep the meaning of the integrated
rules, including the static rejection of every literal index into a `[T; 0]` (`fixed-size-arrays.legality-9`,
with its negative fixture), which no run-time panic replaces: moving a non-`Copy` element out is still an error, and assigning an element still needs `T: Discard`, the new
value written before the old one drops. There is no separate panicking method, so the law holds for every key, std's
or a user's: a key whose `get` is wrong makes `[]` wrong in the same way.

**When the loans start.** Where the base is a place the integrated rules index directly, a `[T; N]`, a `[T]` behind
a reference, or the target of an `OwnsTarget` type such as `Box<[T]>`, and the key is std's, `b[k]` is the built-in
place projection, with its bounds check at the access: the loan is that of the base place, and a two-phase use of it
works as for any place. Where reaching the base or applying the key calls a method (a `deref_var` on the chain, or a
user key's `get_var`), the exclusive loan starts at that call, as for any `&var self` method:

```metel
fun main() {
    var a: [u64; 3] := [0, 1, 2];
    a[a[0]] = a[1];               // the right side, then the key `a[0]`, then the exclusive access
    var xs: List<Counter> := List::new();
    xs.push(Counter::new());
    let n := xs.len();
    xs[0].add(n);                 // `xs[0].add(xs.len())` is an error: the access has started the loan
    xs[xs.len() - 1].add(1);      // accepted: the key runs before the access
}
```

Operands are evaluated in the integrated order: an assignment's right side first, then the base place, then the key,
then the access. The calls of section 3b's chain and the key's `get` or `get_var` belong to the access: they run
after the key is evaluated, so a key that reads the same sequence is read before any exclusive loan on it starts.
`xs[xs.len() - 1] = 9` on a non-empty list is accepted: `xs.len()` runs, then `deref_var`, then the store. Its fixture
stands beside the array's.

**Literals.** `xs.get(0)` needs its `0` to be a `u64`, and today a bound does not give a literal its type
(`types/primitives.md`, legality-3: the type is supplied by context, or `i64`). This RFC adds the general rule, as a
defaulting step: when a numeric literal's type is an inference variable still unresolved after the other constraints
of its expression are solved, and the obligations that mention it, directly or through a type that contains it,
hold for exactly one numeric type of the literal's kind, the variable takes that type; otherwise it defaults as
today. So `xs.get(0)` passes a `u64`, `s.get(1..3)` types the range's endpoints `u64` (the obligation is
`Range<?n>: SliceIndex<str>`), and `same(0, 1u32)` still types `0` from unification first. A rigid type parameter is
never chosen this way: in `fun zero<T: Tag>() -> T { 0 }` the literal is an error as today. `s.get(0)` on a text has
no numeric type satisfying `SliceIndex<str>`, so `0` defaults to `i64` and the error names `i64` as not an index of
`str`. As in Rust, a later implementation can change which default applies; std implements `SliceIndex` for no
integer type but `u64`.

## 3b. The base of an index looks through `Deref`

*(Language owner, 2026-12-28.)* A selector and a method call already look through `Deref` and `DerefVar`
(`ownership/dereference.md`, legality-1), and through `&T` and `&var T` as a place projection. The base of an index
does the same. Starting from `a`, the chain is the integrated one: a reference's target as a place, an `OwnsTarget`
type's target as a place, a `Deref` target by `*a.deref()` or, for an exclusive use, `*a.deref_var()`. At each type
`S` reached, and for a `[T; N]` at the `[T]` it unsizes to as part of the same step, the lookup asks whether the
key's type implements `SliceIndex<S>`; the first `S` that does is the base, and `[]` uses that implementation and its
`Output`. The lookup does not restart if the use then fails, a write to a shared place or an `Output` of the wrong
type. Each step counts towards the dereference limit shared with method lookup.

```metel
fun main() {
    var xs: List<i64> := List::new();
    xs.push(1);
    xs[0] = 5;                       // through DerefVar
    let s: &[i64] := &xs;
    assert(s[0] == 5);               // through the reference
    let part := &s[0..1];            // a &[i64]
    let b: Box<[i64; 2]> := Box::new([1, 2]);
    let head := &b[0..1];            // the box's target as a place, then unsized
}
```

`(*s)[0]` stays valid, as `(*x).m()` is beside `x.m()`. The rule is one clause added to the dereference chapter's
legality-1, not a rule of `List`; it applies to `Box<[T]>`, `String` (whose chain reaches `str`, where std's `Range<u64>` key stops it, so `&name[0..3]`
is a range of a `String`'s text; a user key implemented only for `text_os` would go on to it) and every user type whose target can be indexed.

## 3c. Text gets ranges

*(Language owner, 2026-12-28.)* With `[]` defined from `SliceIndex`, every type that has `get` has `[]`.

- **Text gains ranges, not elements.** `&s[a..b]` and `&var s[a..b]` panic unless `a <= b <= s.len()` and both are
  character boundaries; `s.get(a..b)` remains the form that cannot fail. For `s := "héllo"`, `&s[1..3]` is `"é"`,
  `&s[1..2]` panics, `&s[6..6]` is the empty text at the end, and `s[0]` is an error: `u64` is not an index of text,
  since a byte is not a character. A `str` range is unsized, so `s[0..2] = ..` is an error, as for `[T]`.
- **`text_os` gains nothing yet.** It has no positions: a valid range of platform text is not defined (on Windows its
  bytes are WTF-8, meaningful only inside the process). Its bytes stay indexable through `as_bytes()`.
- **RFC-0277 section 4a is amended.** Its rule that text has no `[]` that can fail gave text a path to a total `[]`
  with no break; text now takes the arrays' path. A program that must never panic on an index uses the
  `panicking_index` lint of metel-core#2605, which fires on each `[]` not proved in range (a literal on a `[T; N]`
  now; branded and proved positions later). The protection exists once #2605 activates `@deny`, which is a reserved
  attribute today (`T0061`), and the lint's default is decided at B1. Before B1, a panicking `[]` can still become an
  error where it is not proved; the rewrite is per use: a read `a[k]` becomes `*a.get(k).yolo()`, a borrow `&a[k]`
  becomes `a.get(k).yolo()`, a write `a[k] = v` becomes `*a.get_var(k).yolo() = v`, and an exclusive borrow `&var a[k]` becomes
`a.get_var(k).yolo()`. That last call starts its loan where it runs, not where the borrow is used, so a call such as
`bump(&var a[0], a[1])`, valid on an array whose index is a built-in place, needs its other arguments evaluated
first: `let x := a[1]; bump(a.get_var(0).yolo(), x)`. The rewrite tool does that hoisting, or reports the call.
- **RFC-0011** takes `SliceIndex` as the meaning of `[]`; its own `Index` aspect, if it keeps one, is this one, and
  RFC-0277's proposal of a total `Index` is metel-core#2605's.

## 4. `List<T>`'s storage

- **One buffer.** A list's elements are contiguous, in index order, in at most one allocation in the global heap.
  Its capacity, the number of elements the buffer holds before it grows, is at least its length. A list with no
  capacity, and a list or box whose elements have size zero, holds no allocation. `into_list` and
  `into_boxed_slice` keep the element count and the elements' drop obligations in every case; which allocation they
  keep is section 2's. A new length or capacity is checked before the buffer's size in bytes is computed from it,
  and that product is checked too: an overflow of either is an allocation failure. With elements of size zero no
  bytes are allocated, and only the length is checked.
- **Growth moves the elements.** `push` may allocate a larger buffer, move the elements to it and free the old one.
  No reference into the list can observe that: `push` takes `&var self`, so no `&[T]` or `&T` borrowed from the list
  is live across it, and borrow checking rejects a program that tries (RFC-0122):

  ```metel
  fun main() {
      var xs: List<i64> := List::new();
      xs.push(1);
      xs.push(2);
      match (xs.get(0)) {
          Some { value } => {
              xs.push(3);         // error: `xs` is borrowed by `value`, used below
              println(value.to_string());
          },
          None => {},
      }
      match (xs.split_at_var(1)) {
          Some { value } => {
              let (left, right) := value;
              left[0] = right[0]; // both halves live together: they do not overlap
          },
          None => {},
      }
      xs.push(4);                 // accepted: neither half is used after this point
  }
  ```

  A half from `split_at_var`, or a view passed through a helper that returns it, holds the same loan and is rejected
  across a `push` in the same way. Today's interpreter does not check this and is safe only because its storage is
  reference-counted and never moves its elements; section 5 makes the check a condition of the storage that moves.
- **Capacity is not part of the contract.** How much a list grows by, and when it shrinks, is not specified and not
  observable except as performance; `with_capacity`, `reserve` and `capacity` are a later library addition. An
  allocation failure is handled as `Box`'s is (RFC-0289).
- **Dropping a list** drops its elements in index order and then frees the buffer. For drop checking it uses what
  dropping its `T`s uses, the integrated fact for std's buffers in the global heap
  (`borrow-checking.liveness.legality-4`).
- **Allocators.** A list in another allocator, `List<T, A>`, and the general rule for what dropping its buffer uses
  are RFC-0143's (section 6.4, Raw storage, typed handles and custody, v0.20.0). This RFC fixes `List<T>` in the
  global heap only.
- **Native.** `List<T>` is implemented natively by std; a `List<T>` written in Metel is metel-core#276, which this
  contract neither needs nor blocks.

## 5. What changes

**The spec.** `types/arrays.md`:
- the two sentences saying the split is not final, and its Gap callout, are removed, and the GAP-TYPES-002 record
  is closed (its Resolution names this RFC);
- the common operations of section 3 become rules, with the panic of `a[i]` and of a range stated as dynamic
  semantics.

`types/list.md` and `runtime.md`:
- `List<T>`'s table follows section 3: `len` and `get` change, `List::from` takes a `&[T]`, `from_array` and
  `into_boxed_slice` are added, `set` is removed and `replace` added;
- the storage contract of section 4 becomes rules.

`types/box.md` gains `into_list`. `ownership/dereference.md`'s legality-1 gains the index base (section 3b), and
its examples and those of `types/arrays.md` may drop the `*`. `types/primitives.md`'s legality-3 gains the literal
rule of section 3a. `SliceIndex` is declared in std, and `types/text.md`'s `get` and `get_var` are restated over it;
`types/text.md` gains the range `[]` of section 3c and loses its statement that text has no `[]` that can fail, and
`types/arrays.md`'s index rules are restated as `SliceIndex`'s. `types/text.md`'s range rule and the rejection of
`s[a..b]` it states are replaced by section 3c's, with fixtures for an interior byte, an empty range at the end, a
`&var` range and the continued rejection of `s[i]`. `attributes/lang-items.md`'s key table gains `slice_index`.
`runtime.md`'s Array Methods table (`len` returns `u64`) changes with the List table. Examples that read a
`get` result as a value change: `functions/error-propagation.md`'s `sum_first_two` reads `*xs.get(0)?`, and
`expressions/references.md` passes `&[1, 2, 3]` to `List::from`. `reference/error-codes.md`'s `R0004` ("an array index is
negative or ≥ the array length") becomes an index or range out of range, or a text range off a character boundary;
an index is a `u64`, so "negative" goes. RFC-0277 (section 4a, and its table's `Range<u64>` row) and RFC-0011
gain notes pointing here. Each new rule carries a Pending marker naming the implementation issue, and a
`pending:` fixture.

**The implementation** is one issue in the Rewrite backlog: the new operations, `u64` lengths, `get` returning a
reference, `replace`, and the removal of `set`. It builds on metel-core#2594, which moves the compiler to unsized `[T]`.
Storage that moves on growth ships only with borrow conflicts (metel-core#847) and origins across calls
(metel-core#848) checked, or with run-time enforcement of the same rules: a growth that would move the elements while
a view of them is live is refused at run time. Keeping the old buffer alive is not enough, since growth moves the
elements out of it, so a view of a `List<String>` would read slots with no value in them.

**Programs.** `len()` returning `u64` changes code that compares a length with an `i64`, and `set` becomes an index
assignment or `replace`. There are no releases before B1, so the repository's programs are updated with the implementation.

## 6. Prior art

| | fixed | view | growable | boxed | out-of-range `[]` |
|---|---|---|---|---|---|
| Rust | `[T; N]` | `&[T]`, `&mut [T]` | `Vec<T>` | `Box<[T]>` | panics; `get` returns `Option` |
| Zig | `[N]T` | `[]T` | `std.ArrayList(T)` | an allocated `[]T` | safety-checked panic |
| Swift | none | `ArraySlice<T>` | `Array<T>` | none | traps |
| Go | `[N]T` | `[]T` (also grows) | `[]T` with `append` | none | panics |
| C++ | `std::array` | `std::span` | `std::vector` | `unique_ptr<T[]>` | undefined (`[]`); `at` throws |

Metel's split is Rust's, with Rust's length type (`usize`, here `u64`) and its panicking `[]` beside `get`.

## 7. Alternatives considered

1. **A total `Index` now** (RFC-0277's proposal to RFC-0011; the lint of section 3c is the opt-in form). `a[i]` would remain only where it is known in range,
   and every other access would be `get`. Until brands or proofs exist almost every index would become `get`, and
   most programs and integrated text would break. Deferred to metel-core#2605 *(language owner)*.
2. **Keep `i64` lengths.** Avoids changing comparisons with `i64` counters, at the price of a cast at every
   `a[a.len() - 1]` and a difference from text. Not taken *(language owner)*.
3. **Keep `List::set`, or drop its exchange.** Its exchange, returning the old value, is an operation an assignment
   cannot spell, so it stays as `replace` on every sequence; the name `set` suggested a plain assignment, which
   `b[i] = v` already is. Dropping the exchange left no way to move a non-`Copy` element out of a sequence and put
   another in its place. Not taken *(language owner)*.
4. **Implicit conversion from `List<T>` to `Box<[T]>`.** It may move every element, so it is a method.
5. **Separate names for range access** (`get_range`, or `slice`), or renaming text's `get(r)` to `get_range(r)`.
   Each keeps two names for one operation, or moves integrated text to a name that sequences need only because they
   lack `SliceIndex`. Not taken *(language owner)*.
6. **`(*list)[i]`, or indexing as `List`'s own operation.** The first leaves a `*` at most indices of lists, boxes
   and slices; the second is a local exception that `Box<[T]>` and every user `Deref` type would repeat. Not taken
   *(language owner)*.
7. **Text without `[]` until positions are proved** (RFC-0277 section 4a as integrated). Keeps a path to a total `[]`
   with no break, at the price of one rule for arrays and another for text. **A clamping `[]` for text**, as
   Python's slices: never fails, but silently gives a different part. **`[]` through `SliceIndex` except for text**:
   a stated exception. Not taken *(language owner)*.

## 8. The former open questions

| # | Question | Answer |
|---|---|---|
| 1 | A mutable slice, and its spelling | `&var [T]` (RFC-0172); `split_at_var` added (section 3) |
| 2 | The relationship to RFC-0067's anchors | a slice is a reference, its origin its anchor (RFC-0067, RFC-0122 section 8); `[T]` unsized, so `&[T]`, the spelling decided 2026-12-25 |
| 3 | Const-generic `N` for `[T; N]: Copy` | RFC-0132's comptime parameters (metel-core#726) |
| 4 | `Value::Array`'s representation | not a question of the spec; the new pipeline represents slices as it chooses |
| 5 | Release order against #579 and #267 | moot: v0.18.0 is a spec release, and the move check is on by default since v0.17.0 |
| 6 | A `List<T>` written in Metel | metel-core#276, outside this RFC |
| 7 | What `Box<[T]>` needs | RFC-0172 sections 3 and 5 and RFC-0289 section 6 |
| 8 | The drop fact of `List<T>`'s buffer | the integrated global-heap fact (section 4); `List<T, A>` is RFC-0143's |
| 9 | Whether `a[i]` keeps panicking | it does, and text's ranges join it (section 3c); a total `Index` and the `panicking_index` lint are metel-core#2605 |

## Open questions

None.

## History

- 2026-07-25: drafted with the questions of fixed arrays, views and the growable list together.
- 2026-07-27: the role of `T[]` as a `Copy` borrowed view split out as RFC-0126 (`4-implemented`).
- 2026-08-13: the question of a `List<T>` written in Metel split out as RFC-0133, merged back as a note on
  2026-12-04 (now metel-core#276).
- 2026-09-28 and 2026-09-29: judged low priority; the bare, unchecked `T[]` adopted as the interim model.
- 2026-12-15: scheduled into v0.18.0's Storage contract stage.
- 2026-12-21 to 2026-12-27: slices given origins (Memory model settlement); `[T]` made unsized and spelled `&[T]`
  (RFC-0172); `Box<[T]>` specified (RFC-0289); the drop fact and the indexing question added.
- 2026-12-28: rewritten as the storage contract.

## References

- RFC-0053 (fixed-size arrays), RFC-0054 (`List<T>`), RFC-0126 (`T[]` as a borrowed view): the roles this RFC states.
- RFC-0172 (sized and unsized kinds), RFC-0289 (`Box<T>`), RFC-0277 (text): the integrated design it builds on.
- RFC-0067 and RFC-0122: origins and borrow checking for slices.
- RFC-0132 (metel-core#726): comptime array sizes.
- RFC-0143: allocators and `List<T, A>`.
- RFC-0011 and metel-core#2605: `Index`, and indexing that cannot fail.
- metel-core#1292 (this contract), #2594 (unsized `[T]` in the compiler), #276 (a `List<T>` in Metel), #2455
  (for-in through `Iterable`).

---

## Decision

**Outcome:** accepted (2026-12-28, language owner) after a review round (3 high, 8 medium, 1 low) and a confirmation
round (1 high, 5 medium, 1 low), all addressed.
**Target:** v0.18.0, Storage contract stage (design half); the implementation is metel-core#2606 in the Rewrite
backlog.
