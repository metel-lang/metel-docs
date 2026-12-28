---
id: rfc-0124
title: "Sequence Types: Fixed Arrays, Slices, and the Growable List"
date: '2026-07-25'
status: under-review
updated: '2026-12-28'
tracking: 'https://github.com/metel-lang/metel-core/issues/1292'
bucket: core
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
- `List::set` exists, the spec says, "because index assignment through an immutable `[T]` is not allowed". With
  `&var [T]` (RFC-0172) it is allowed, so `set` is a second spelling of an assignment.

## 1. The roles

**`[T; N]` is an inline, fixed-size array.** It owns its `N` elements and is stored where the value is: in a local,
a field, another array or a box. Its length is part of its type, a constant expression of type `u64` (integrated).
It is `Copy` when `T` is, by `extend<T: Copy, comptime N: u64> [T; N]: Copy;` once RFC-0132's comptime parameters are
integrated (metel-core#726); until then the compiler's rule for it stands (#263). It is `Clone` when `T` is, and
dropping it drops its elements in index order.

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
| `[T; N]` | `List<T>` | `List::from_array(a)`, moving the elements; new |
| `List<T>` | `Box<[T]>` | `list.into_boxed_slice()`, keeping the elements in place when the buffer is full and moving them otherwise; new |
| `Box<[T]>` | `List<T>` | `b.into_list()`, keeping the allocation; new |

Nothing else converts. In particular a `&[T]` does not convert to a `&[T; N]` (a checked `as_array` is a later
library addition), a `List<T>` does not convert to a `[T]` value, which has none, and no conversion copies elements
implicitly. `List::from` took a `[T]` by value and "copied" its elements; with unsized `[T]` it takes a `&[T]` and
clones, which for a `Copy` element is a copy.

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
| `swap` | `(&var self, i: u64, j: u64)` | panics |

- **Indexing keeps its panic** *(language owner, 2026-12-28)*. `a[i]` out of bounds panics on arrays, slices, lists
  and boxes, as the integrated spec states, and `get` is the form that cannot fail. Text gets the same rule for
  ranges (section 3c). Indexing that cannot fail, through a literal on a `[T; N]`, a branded position or a proved
  index, and the `panicking_index` lint, are designed on metel-core#2605. Nothing here rules it out: a total form can
  be added beside `a[i]`.
- **`split_at_var`** answers the question this RFC carried since 2026-10-01: one exclusive slice splits into two
  that do not overlap, each borrowing the receiver, so divide-and-conquer over one list needs no copy. Like the text
  operations that return a reference, it is trusted std code until anchors are checked across calls (metel-core#848).
- **Moving an element out by index** is not allowed for a `T` that is not `Copy`, as for any place behind a
  reference. `swap` and, on a list, `pop` move elements; more (`remove`, `insert`, `retain`) is library growth.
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
that cannot fail. Nothing replaces its return of the old value; `swap` moves one element out in exchange for another. `get` and
`len` move to the common table above, with `get` returning `Option<&T>`. The closure methods (`map`, `filter`,
`fold`, `find`, `concat`) are unchanged by this RFC; their receivers follow the for-in design of metel-core#2455.
`Box<[T]>` gains `into_list(self) -> List<T>`.

## 3a. One `get` for elements, ranges and text

*(Language owner, 2026-12-28.)* `get` takes an element index or a range through one aspect, as Rust's `SliceIndex`
does, so the name is the same for every sequence and for text:

```metel
aspect SliceIndex<S: ~Sized> {
    type Output: ~Sized;
    fun get(self, s: &S) -> Option<&Self::Output>;
    fun get_var(self, s: &var S) -> Option<&var Self::Output>;
    // and `index`, `index_var`: section 3c
}
extend<T> u64: SliceIndex<[T]> { type Output = T; .. }           // in range: i < len
extend<T> Range<u64>: SliceIndex<[T]> { type Output = [T]; .. }  // in range: a <= b <= len
extend Range<u64>: SliceIndex<str> { type Output = str; .. }     // and on character boundaries
```

`[T]`'s `get<I: SliceIndex<[T]>>(&self, i: I) -> Option<&I::Output>` is `i.get(self)`, and `get_var` likewise.
Text's `get(r)` and `get_var(r)` (RFC-0277) become the same generic methods over `SliceIndex<str>`, with
`Range<u64>` their one implementation, so `s.get(1..3)` is written as before and
`u64` is not an index of text, as RFC-0277 decided. The implementations are std's, and a user type may implement
`SliceIndex` for its own sequence. `[]` is defined through the same aspect (section 3c).

**Literals.** `xs.get(0)` needs its `0` to be a `u64`, and today a bound does not give a literal its type
(`types/primitives.md`, legality-3: the type is supplied by context, or `i64`). This RFC adds the general rule: where
an unsuffixed numeric literal's expected type is a type parameter, and exactly one numeric type of the literal's kind
satisfies the parameter's bounds, the literal takes that type; with none or several, the rule stands as it is. So
`xs.get(0)` passes a `u64`, and `s.get(0)` on a text is the error that `u64` is not a `SliceIndex<str>`.

## 3b. The base of an index looks through `Deref`

*(Language owner, 2026-12-28.)* A selector and a method call already look through `Deref` and `DerefVar`
(`ownership/dereference.md`, legality-1), and through `&T` and `&var T` as a place projection. The base of an index
does the same: where `a[i]` or `a[a..b]` needs a place it can index, a `[T; N]` or a `[T]`, and `a` is neither, `a`
is replaced along the same chain, by `*a.deref()`, `*a.deref_var()` when the use is exclusive, or a place projection
through a reference, taking the first type `S` for which the index's type implements `SliceIndex<S>` (section 3c),
bounded by the same dereference limit.

```metel
fun main() {
    var xs: List<i64> := List::new();
    xs.push(1);
    xs[0] = 5;                       // through DerefVar
    let s: &[i64] := &xs;
    assert(s[0] == 5);               // through the reference
    let part := &s[0..1];            // a &[i64]
}
```

`(*s)[0]` stays valid, as `(*x).m()` is beside `x.m()`. The rule is one clause added to the dereference chapter's
legality-1, not a rule of `List`; it applies to `Box<[T]>`, `String` (whose chain reaches `str`, so `&name[0..3]`
is a range of a `String`'s text) and every user type whose target can be indexed.

## 3c. `[]` through `SliceIndex`, for text too

*(Language owner, 2026-12-28.)* `[]` is not a rule of each type: it is `SliceIndex`'s panicking form, so every type
that has `get` has `[]`, and it panics exactly where `get` returns `None`.

```metel
aspect SliceIndex<S: ~Sized> {
    type Output: ~Sized;
    fun get(self, s: &S) -> Option<&Self::Output>;
    fun get_var(self, s: &var S) -> Option<&var Self::Output>;
    fun index(self, s: &S) -> &Self::Output;              // panics where `get` returns `None`
    fun index_var(self, s: &var S) -> &var Self::Output;  // likewise
}
```

- **`a[k]` is a place**: `*k.index(&a)`, or `*k.index_var(&var a)` when the use is exclusive (an assignment, `&var`,
  a `var` method), after section 3b's chain has found the base. So `&a[k]`, `&var a[k]` and `a[k] = v` keep the
  meaning of the integrated rules, and `[]` stays a place, as RFC-0277 section 4a requires of it. A `[T; N]` base is
  indexed as the `[T]` it unsizes to; the static rejection of a literal index into `[T; 0]` stays.
- **Text gains ranges, not elements.** `Range<u64>: SliceIndex<str>` gives `&s[a..b]`, which panics unless
  `a <= b <= s.len()` and both are character boundaries; `s.get(a..b)` remains the form that cannot fail. `s[i]` is
  an error, since `u64` is not an index of text: a byte is not a character. A `String` reaches it through its chain,
  `&name[0..3]`.
- **`text_os` gains nothing yet.** It has no positions: a valid range of platform text is not defined (on Windows its
  bytes are WTF-8, meaningful only inside the process). Its bytes stay indexable through `as_bytes()`.
- **A user type** that implements `SliceIndex` for its sequence gets `get`, `get_var` and `[]` together; the
  implementations are checked to agree only by the library's tests, as `Eq` and `Hash` are.
- **RFC-0277 section 4a is amended.** Its rule that text has no `[]` that can fail gave text a path to a total `[]`
  with no break. Text now takes the arrays' path instead: `[]` panics, and a program that must never panic on an
  index uses the `panicking_index` lint of metel-core#2605. That lint fires on each `[]` not proved in range (a literal
  on a `[T; N]` now; branded and proved positions later), a module or package may `@deny` it, and its default is
  decided at B1. Making a panicking `[]` an error where it is not proved remains possible before B1, as a mechanical
  rewrite to `get(k).yolo()`.
- **RFC-0011** takes `SliceIndex` as the meaning of `[]`; its own `Index` aspect, if it keeps one, is this one.

## 4. `List<T>`'s storage

- **One buffer.** A list's elements are contiguous, in one allocation in the global heap, in index order. Its
  capacity, the number of elements the buffer holds before it grows, is at least its length.
- **Growth moves the elements.** `push` may allocate a larger buffer, move the elements to it and free the old one.
  No reference into the list can observe that: `push` takes `&var self`, so no `&[T]` or `&T` borrowed from the list
  is live across it, and borrow checking rejects a program that tries (RFC-0122):

  ```metel
  fun main() {
      var xs: List<i64> := List::new();
      xs.push(1);
      let first: &i64 := xs.get(0).unwrap();
      xs.push(2);                 // error: `xs` is borrowed by `first`, used below
      println(first.to_string());
  }
  ```

  The current interpreter does not check this (a gap recorded on `as_slice`, closed in the Storage contract stage by
  this rule and the implementation issue below).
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
- the two sentences saying the split is not final, and its Gap callout, are removed, and GAP-TYPES-002 is closed;
- the common operations of section 3 become rules, with the panic of `a[i]` and of a range stated as dynamic
  semantics.

`types/list.md` and `runtime.md`:
- `List<T>`'s table follows section 3: `len` and `get` change, `List::from` takes a `&[T]`, `from_array` and
  `into_boxed_slice` are added, `set` is removed;
- the storage contract of section 4 becomes rules.

`types/box.md` gains `into_list`. `ownership/dereference.md`'s legality-1 gains the index base (section 3b), and
its examples and those of `types/arrays.md` may drop the `*`. `types/primitives.md`'s legality-3 gains the literal
rule of section 3a. `SliceIndex` is declared in std, and `types/text.md`'s `get` and `get_var` are restated over it;
`types/text.md` gains the range `[]` of section 3c and loses its statement that text has no `[]` that can fail, and
`types/arrays.md`'s index rules are restated as `SliceIndex`'s. RFC-0277 (section 4a) and RFC-0011 gain notes
pointing here. Each new rule carries a Pending marker naming the implementation issue, and a
`pending:` fixture.

**The implementation** is one issue in the Rewrite backlog: the new operations, `u64` lengths, `get` returning a
reference, and the removal of `set`. It builds on metel-core#2594, which moves the compiler to unsized `[T]`.

**Programs.** `len()` returning `u64` changes code that compares a length with an `i64`, and `set` becomes an index
assignment. There are no releases before B1, so the repository's programs are updated with the implementation.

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
3. **Keep `List::set`.** It returns the old value, which an assignment does not; but `get_var` and `swap` cover what
   it did, and two spellings of one assignment are one too many.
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

**Outcome:** *(pending)*
**Target:** *(set when accepted)*
