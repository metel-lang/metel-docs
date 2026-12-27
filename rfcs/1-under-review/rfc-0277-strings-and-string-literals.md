---
id: rfc-0277
title: "Strings and String Literals"
date: '2026-12-04'
updated: '2026-12-15'
status: under-review
bucket: extended
tracking: 'https://github.com/metel-lang/metel-core/issues/2113'
---

> **Revised 2026-12-14.** Completed against the current reference rules and the owning pointer (RFC-0289): owned
> non-growable text is `Box<str>`, the spelling of `str` follows RFC-0124's answer for slices, what the borrowed text can do
> under the first checker is stated (section 6), and the change to today's programs is listed (section 8). The literal now takes its type
> through an aspect (section 3, option D), which generalizes the first draft's option C, and prior art is compared.

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15)

> **Revised 2026-12-26 (adversarial review against the integrated RFC-0172, RFC-0289, RFC-0242 and anchors; 14
> findings).** The language owner decided four questions the review raised, after a second discussion the same day:
> a literal borrows from nothing, an empty origin that satisfies every anchor, and a function returns one through an
> anchor its caller chooses, with no new syntax (section 3a); `FromStringLiteral` is open to every type, with a
> constructor that cannot fail (section 3); `&String` reaches `&str` through a general conversion by `Deref`, for every
> `Deref` type (section 2, open question 2); and `+` on text follows operand modes proposed to RFC-0011: a `String` on
> the left is consumed and reused, the right operand is borrowed, and `&str + &str` gives a `String` (section 5).
> *(2026-12-27, language owner; open question 4.)* A text is a run of bytes, normally UTF-8 but not promised to be, as
> in Go: file names, environment variables and arguments are ordinary `String`s, slicing checks only bounds, and
> `chars()` replaces a malformed sequence with U+FFFD (section 7a). Valid UTF-8 as a type of its own (`str.utf8`) is
> deferred to refinement types (RFC-0202). This RFC is the simpler version to accept now: everything that waits for
> another design is deferred to that design's RFC, even where it brings a breaking change later.
> *(2026-12-27, language owner.)* `[]` on text never panics: it is a place offered only where its index cannot fail
> (positions branded to their text, later), and fallible access is `get` and `get_var`, which return an `Option`
> (section 4a); RFC-0011 is proposed the same rule for `Index`, and RFC-0124 the question for arrays. The other findings are fixed in place:
> the storage of `Box<str>` (section 1), unsized places under a box (section 1), inference and constants for literals,
> escapes and patterns (section 3), the range rule and `u64` positions (section 4), comparisons, `Display`,
> interpolation and changing methods (section 5), what each checker stage allows (section 6), and the change list
> (section 8).

## Summary

This RFC settles what text is in Metel:

- A text is a run of bytes, normally UTF-8 but not promised to be (section 7a).
- `String` owns a text that can grow.
- `str` is the text itself, a type without a fixed size; a program uses it as `&str` (a borrowed text or a part of one) or
  `Box<str>` (an owned text that cannot grow).
- A string literal takes the text type its context expects, through an aspect that any type can implement; with no context it
  is a `&str`.
- Lengths and positions count bytes.

It follows the answer for sequences (RFC-0124): `str` is to `String` as `[T]` is to `List<T>`. Nothing here is accepted or
implemented.

## Motivation

There is one text type today, the built-in `String`. It owns its text, and a literal has that type.

1. **Reading consumes.** `println`, `contains`, `starts_with` and other functions take a `String` by value. Under the move
   check, which is on by default, this is rejected:

   ```metel
   let t := "abc";
   if (t.contains("b")) { println(t); }
   println(t);                            // error: use of moved value `t`
   ```

   Every function that only reads a text should borrow it, and there is no type for a borrowed text.
2. **A literal is an owned value.** Its text is fixed in the program, and using it twice by value needs a `clone`.
3. **Positions are slow.** `len`, `char_at` and `substring` count Unicode scalar values, so each call walks the text.
4. **Parts are copies.** `trim`, `substring` and `split` allocate new texts, because no type can describe part of one.
5. **Every program sees the answer.** Changing the type of a literal later changes nearly every example, so it should be
   decided early (Storage contract theme).

---

## 1. The types

| Type | Meaning | Size |
|---|---|---|
| `String` | Owns a text that can grow | a pointer, a length and a capacity |
| `str` | A text; not used on its own | unsized (RFC-0172) |
| `&str` | Borrows a text, or a part of one | a pointer and a length in bytes |
| `&var String` | Can change the text and its length | a pointer |
| `Box<str>` | Owns a text that cannot grow (RFC-0289) | a pointer and a length in bytes |

A text is a run of bytes. Literals, `push(c: Char)` and the operations that build text from `Char`s produce UTF-8, and
most text is UTF-8, but a `str` does not promise it: a file name or a file's contents may hold any bytes (section 7a).
`s.is_utf8()` tells whether a text is valid UTF-8.

`Box<str>` is this RFC's *(moved from RFC-0289 section 6, 2026-12-26)*: its construction (`s.into_boxed()`, section 2), its
metadata (the length in bytes, which never changes) and its drop, which drops nothing
before the storage is released. RFC-0289 gives the owning-pointer contract it uses (spec `types/box.md`).

**Its storage** *(revised 2026-12-26, review finding 4)*. A `Box<str>` owns exactly as many bytes as its length, so the
length is the whole layout its release needs. `Box::new` does not apply, since it takes a sized value; std builds a
`Box<str>` itself, in trusted code:

- `s.into_boxed()` consumes the `String`. When its capacity is larger than its length, the allocation is shrunk to the
  length, or the bytes are moved to an allocation of that size; an allocation that fails panics, as `Box::new` does.
  An empty text keeps no allocation (spec `spec.types.box.representation.legality-1`): its old buffer, if any, is freed.
- `String::from(b)` takes over the box's allocation with a capacity equal to its length, and copies nothing. Growing the
  `String` later reallocates as any `String` does.
- Exactly one owner releases the allocation, in both directions.

**`Box<str>` and the unsized-place rules** *(review finding 5)*. `*b`, for `b: Box<str>`, is an unsized place, and the
rule that an unsized place is not read, copied, moved or assigned as a whole (`spec.types.sized.unsized-places.legality-2`)
takes precedence over moving a box's whole target (`spec.types.box.moving-out.legality-1`) and over nested narrowing:
`let t := *b` and `*b = *c` are errors, and the target is never moved out. A borrow of a byte range under it,
`&(*outer.text)[0..1]`, is a loan of the whole indexed place `*outer.text`, so it forbids moving `outer.text` while it
lives, and leaves the other fields of `outer` usable. `str` is `Discard`, and dropping one does nothing.

**`Clone`.** `String: Clone` stays: a clone is a new `String` with the same bytes, which later changes to either do not
affect (spec `ownership/clone.md`). `Box<str>` is `Clone` through an implementation of its own, which allocates a copy;
the general `Clone` of `Box` needs a sized target (`spec.types.box.aspects.legality-1`).

`&var str` exists, as an exclusive borrow of any unsized place does (`spec.types.sized.unsized-places.legality-1`),
but std offers no method that changes a `str`'s bytes in the first version: changing a character can change its number
of bytes, and the operations that keep the length (ASCII case changes) can come later. *(Amended 2026-12-25, RFC-0172
review.)* An exclusive borrow of a byte range, `&var (*p)[0..1]`, is a loan of the whole indexed place
(`spec.ownership.borrow-checking.places-and-loans.legality-2`), so two of them over one text conflict, whatever the
ranges.

**Spelling follows the slices.** RFC-0124's open question 2 chose, on 2026-12-25, an unsized `[T]` used behind `&` (its
option a). Text takes the same answer: `str` is unsized, a borrowed text is `&str`, and `&String` and `Box<str>` follow
RFC-0172 sections 3 to 5.

**The split is kept** *(decided 2026-12-26, language owner)*. After a look at Rust's experience (the `str`/`String`
pair is a common beginner question, partly from RFC 0060's rename of `StrBuf` to `String`) and at the designs that
avoid a split (Swift's copy-on-write `String`, which brought the split back as `Substring`; the immutable strings of
Java, C# and Go; Zig's bytes), Metel keeps an owned `String` and a borrowed `&str`, as `List<T>` and `&[T]`. What makes
Rust's split hard to use is softened by two rules of this RFC instead of a rename or a single type: a literal is a
`String` where one is expected (sections 2 and 3), and `&String` converts to `&str` implicitly (section 2). Renaming the pair
(`Text`, `StrBuf`) and a single value type with copy-on-write were considered and not taken: `String` is the name
newcomers look for, and copy-on-write hides counting and allocation that Metel's ownership makes explicit.

**`str` as an unsized type.** *(Moved from RFC-0172, 2026-12-26, language owner.)* RFC-0172 defines the unsized kind
with `[T]`; this RFC adds `str` to it:

- `str` is a text, a run of bytes whose length is not part of the type. It is unsized
  (`spec.types.sized.unsized-types.legality-1`, which gains `str` beside `[T]`), and it is the lang item `str`,
  declared `@lang::str struct Str { .. }` with `str` its spelling, as `[T]` is `Slice<T>`.
- A pointer to a `str` carries the number of bytes, a `u64`, as its metadata
  (`spec.types.sized.pointers-to-unsized-values.legality-2`); `len()` reads it.
- `*p`, for a pointer `p` to a `str`, is a place: it may be borrowed, `&*p`, `&var *p`, and sliced where the range
  cannot fail (section 4a): a part of a `str` place is a place of type `str`. A borrow of a part borrows the whole
  indexed place, as an index does (`spec.ownership.borrow-checking.places-and-loans.legality-2`).
- `str` has no `Deinit` of its own, and a `Deinit` for it is an error; dropping a `Box<str>` drops nothing before the
  storage is released (spec `types/box.md`, drop).
- An aspect may be implemented for `str` (`extend str: Display`), since an aspect's `Self` starts without `Sized`
  (`spec.types.sized.the-sized-aspect.legality-6`); its sized-only methods are omitted.
- `&String` to `&str` is not an unsizing conversion: the target is a different value (`spec.types.sized.unsizing.legality-1`
  keeps the address). It is the conversion through `Deref` of section 2.
- Integration adds `str` to RFC-0172's lang keys and the `str` metadata row, and `spec.types.primitives`' `u64` ranges
  index a `str` place as they index a `[T]` place.

## 2. Conversions

| From | To | How | Cost |
|---|---|---|---|
| `&String`, `&Box<str>` | `&str` | implicit where a `&str` is expected, through `Deref` | none |
| `&str` | `String` | `String::from(s)` or `s.to_string()` | one allocation and a copy |
| `String` | `Box<str>` | `s.into_boxed()` | may shrink the allocation |
| `Box<str>` | `String` | `String::from(b)` | none |
| literal | `&str` | its type | none |
| literal | `String` | where a `String` is expected | one allocation |
| `List<u8>` | `String` | `String::from_bytes(bytes)` | none |
| `String` | `List<u8>` | `s.into_bytes()` | none |
| `&[u8]` | `&str` | `str::from_bytes(b)` | none |
| `&str` | `&[u8]` | `s.as_bytes()` | none |

**The conversion through `Deref`** *(decided 2026-12-26, language owner; open question 2)*. `String` implements
`Deref<Target = str>` and `DerefVar`, as `Box<str>` does through `Box`. The conversion is not a rule for text: it is an
amendment to the dereference chapter (spec `ownership/dereference.md`, RFC-0242) for every `Deref` type.

- **Where.** At the positions where the unsizing conversion applies (`spec.types.sized.unsizing.legality-1`: an
  argument, an operand of an operator, which is an argument of its aspect's method, an annotated binding, a returned
  value, a field of a constructor, an element of a literal), an expression
  of type `&P` where `&U` is expected, and `P` is not `U` and implements `Deref<Target = U>`, is `p.deref()`; `&var P`
  where `&var U` is expected is `p.deref_var()`, which needs `DerefVar`, and `&var P` where `&U` is expected is
  `(&*p).deref()`. The steps repeat while the types differ, by the shortest chain of `Target`s, and stop at the first
  type that is expected; a chain that does not reach it, or a cycle, is no conversion.
- **What it borrows.** The result borrows what the reference it starts from borrows, by the receiver rule of elision
  (spec `types/anchors.md`, elision 3).
- **What it covers.** `&String` to `&str`, `&Box<T>` to `&T`, and `&List<T>` to `&[T]` once `List<T>` implements
  `Deref<Target = [T]>`. This replaces the integrated sentence that `&List<T>` does not convert implicitly to `&[T]`
  (spec `types/list.md`); `as_slice()` stays, and RFC-0172 section 6's migration may drop the calls.
- **What it does not.** A value is never borrowed implicitly: `read(s)` with `s: String` and `fun read(t: &str)` is
  still a move of `s` and an error, whose diagnostic suggests `read(&s)`. Method calls and selectors keep their own rule
  (`spec.ownership.dereference.deref-and-derefvar.legality-1`), so `s.len()` and `b.len()` reach `str`'s methods with no
  conversion, and an `OwnsTarget` value keeps its place rule (spec `types/box.md`).

Rust has the same coercion (deref coercion); Swift has none and relies on overloads; Go and Zig have no `Deref`.

## 3. Literals

| Option | `let s := "a"` | For | Against |
|---|---|---|---|
| **A. `&str`** | a borrow of text that lives as long as the program | Using a literal twice is free. Says what it is | A field of type `String` needs a conversion. Needs references that can be stored |
| **B. `String`** | an owned text, as today | No change | `clone` or a fresh literal for each use. Reading functions take `&"a"` |
| **C. `&str`, and `String` where one is expected** | `&str`. `let s: String := "a"` is an owned text | The common cases need nothing extra | One expression has two types, as a number literal does |
| **D. Any type through an aspect** | `&str` by default; any type that implements `FromStringLiteral` where it is expected | The rule of C without a list of types: `String`, `Box<str>`, a C string (RFC-0027) or a library's rope can all be written as literals | An aspect and a language item for literals; a check at compile time that the text suits the type |

Proposed: D. It is option C stated once for every type instead of for `String`. Unsuffixed number literals already take the
numeric type their context expects and default to `i64` (spec `types/primitives.md`); D gives text the same shape, open to
types outside `std::core`. Swift's `ExpressibleByStringLiteral` works this way.

```metel
@lang::from_string_literal
aspect FromStringLiteral requires Sized {
    fun from_literal(text: &str) -> Self;      // total: no failure path
}
```

`String`, `Box<str>` and `&str` implement it in `std::core`, and any type may.

**Open, with a constructor that cannot fail** *(decided 2026-12-26, language owner; review finding 2)*. `from_literal`
returns a `Self` for every text; it has no failure path, and a panic in it is a bug of its implementation. A type that
must reject some texts (a C string must not hold a zero byte) does not implement it, and gets literals when comptime
(RFC-0132) can check a text when the program is compiled. Then:

- **Constants.** For the three std types the compiler builds the value directly instead of calling `from_literal`: a
  `&str` points at static data, and a `String` or `Box<str>` is a new allocation holding a copy, made each time the
  literal is evaluated. So their literals are constant operations, and `let TEXT: String := "a constant";` stays valid
  (spec `declarations/variables/constants.md`). A literal of any other type is a call of `from_literal`, which a
  constant rejects with `T0055`, as for any call.
- **Generic code.** A literal of a type `T: FromStringLiteral` is `T::from_literal(text)` through `T`'s evidence, and
  needs no check, since no implementation rejects a text.
- **What `text` borrows.** `text`'s anchor is the method's own parameter anchor, so an implementation cannot keep it in
  its result: a library's rope or interned text copies what it needs. Only std's `&str` returns the literal's own
  bytes, which the compiler builds directly.

**Inference** *(review finding 7)*. A string literal is typed as an unsuffixed number literal is
(`spec.types.sized-numeric-types.legality-3`): its type is the one the context supplies, by unification within the declaration,
among the types that implement `FromStringLiteral`, and `&str` when nothing chooses. The bound is checked after the
type is chosen. The result has the class of its type: in generic code a `T` literal that is dropped needs `T: Discard`
once linear types are checked.

**Escapes and interpolation** *(review finding 13)*. The text given to the value is the literal after its escapes are
decoded (spec `lexical.md`): `"\${name}"` is a plain literal whose text is `${name}`. A literal with a placeholder is an
interpolation, not a literal of this section (below).

**Patterns.** A string literal pattern matches a scrutinee of type `String`, `&str` or `Box<str>` when their bytes are
equal, as `==` does (section 5). A type that only implements `FromStringLiteral` has no string literal patterns: a
pattern needs equality, which the aspect does not give. The conversion applies to the literal itself, and not to a
variable that holds one. So an allocation happens only where a literal is written and an owning type is expected:

```metel
struct User { name: String }

let u := User(name = "ada");          // the literal becomes a String here
let greeting := "hello";              // &str
let v := User(name = greeting);       // error: expected String, found &str; write String::from(greeting)
```

Where two types are possible and nothing chooses, the literal is a `&str` that borrows from nothing (section 3a), as an
integer literal is an `i64`. A type that needs its text checked gets literals with comptime, as above.

An interpolated literal, `"hi ${name}"`, is a `String`. It is built by appending each fragment and the `Display` text of
each placeholder in order, left to right, as today (spec `lexical.md`, interpolation).

### 3a. A text that borrows from nothing

The text of a literal lives as long as the program, in static storage (RFC-0145). *(Decided 2026-12-26, language
owner; review finding 1.)* Its borrow has an **empty origin**: it holds no loan, so no loan's end invalidates it, and an
empty origin satisfies every anchor. This follows from the anchor model, where an anchor is a set of loans
(`spec.types.anchors`, RFC-0067 section 8), and it is the meaning a left-out anchor in a field already has (elision 5).
It needs no new syntax:

```metel
struct Banner { title: &str }                      // a field's left-out anchor borrows from nothing, as before
let b := Banner(title = "hello");                  // accepted
fun banner<'a>() -> &('a) str { "ready" }          // the caller chooses 'a; only a literal satisfies every 'a
fun first<'a>(s: &str) -> &('a) str { s }          // error: `s`'s loan does not satisfy an anchor the caller chooses
```

A function's anchor parameters are universal at its boundary (`spec.ownership.borrow-checking.outlives`), so a body that
returns a `&('a) str` for an `'a` no parameter mentions can return only a borrow from nothing, and each caller chooses
the anchor it needs. Result elision is unchanged: `fun banner() -> &str` is still an error, and its diagnostic suggests
`fun banner<'a>() -> &('a) str`. A written spelling of "borrows from nothing" in a signature, an empty list `&() T`, a
reserved `'static`, or a `static` anchor, is left to the stored-references work, when a field or a bound needs one.

## 4. Length and positions

| Option | `"héllo".len()` | For | Against |
|---|---|---|---|
| **A. Bytes** | 6 | Constant time. Matches slicing and files | A position can be inside a character |
| **B. Characters** | 5, as today | Looks natural for simple text | Walks the text. A character here is a Unicode scalar value, which is still not what a reader sees as one letter |
| **C. No `len`** | `byte_len()` and `chars().count()` | Nobody has to guess | More to write |
| **D. Opaque positions** | 6, but a position is its own type, made only by searching or iterating | A position is never inside a character, so slicing cannot fail on one | No `s[3..7]`; positions from one text are not checked against another; unfamiliar |

Proposed: A, with byte positions. D is Swift's `String.Index`; it removes the slicing panic, at the price of
arithmetic on positions, which parsers and formats use constantly. This RFC removes the panic without D (section 4a):
integer positions go through `get`, which returns an `Option`, and D's idea returns later as positions branded to
their text, with which `[]` cannot fail.

- **The part between two byte positions** is `s.get(a..b)`, `fun get(&self, r: Range<u64>) -> Option<&str>`, and
  `s.get_var(a..b) -> Option<&var str>`; each result borrows the receiver. There is no `s[a..b]` with integers: section
  4a says why. **The range rule** *(review finding 9)*: `a..b` is valid for a text of length `n` when `a <= b <= n`;
  `2..2` is valid and empty, and `2..0` and `0..n+1` are invalid, and `get` returns `None` for them. A range may cut a
  character in two, `"é".get(0..1)`: the part holds a byte that is not UTF-8 by itself, which a text may (section 7a).
- Searching returns byte positions, which `get` accepts; the total operations of section 4a cover most slicing without
  positions at all.
- `chars()` gives the characters one by one, and `char_indices()` gives each with its byte position. There is no function
  that finds the character at a number, because that has to walk the text.
- Positions are `u64`, the type of array indices and slice ranges (`spec.types.arrays.legality-3`), so a position can
  index `as_bytes()`. `len` returns `u64` *(decided 2026-12-26, open question 3)*.

## 4a. Slicing that cannot panic *(decided 2026-12-27, language owner)*

An operation that looks harmless should not end the program. Rust's `&s[a..b]` panics on a bad range or a position inside
a character, and so did this RFC's first proposal; today's `substring` is total, clamping. Text gets no `[]` that can fail.

**Why fallible access is not `[]`.** `s[p..q]` is a **place**: it names bytes that already lie inside `s`, and the code
around it chooses the use, `&s[p..q]`, `&var s[p..q]`, or a write into an element (spec `ownership/borrow-checking.md`,
places). A `str` exists only as a place, never as a value, since it is unsized (`spec.types.sized.unsized-types.legality-3`).
A `[]` that returned `Option<&str>` would be a value made at the call: `&s[a..b]` would borrow the `Option`, a write
would have no target, and the borrow mode would be fixed inside the operator. `[]` would then be a place for some
indices and a value for others. So fallible access is a method, a value, as Rust's `get` is beside its panicking `[]`.

**What the first version has:**

- `get(a..b) -> Option<&str>` and `get_var(a..b) -> Option<&var str>` for a computed range;
- the total operations, which cover slicing that follows a search: `split_once(sep) -> Option<(&str, &str)>`,
  `strip_prefix(p) -> Option<&str>`, `strip_suffix(p)`, `split_at(i) -> Option<(&str, &str)>`, and `trim`, `split` and
  `lines`, which cannot fail;
- a deliberate panic is written, as everywhere in Metel, with `.yolo()`: `s.get(0..2).yolo()`.

**`[]` where it cannot fail, later.** `[]` on text is a place offered only for an index whose type proves it valid:

| Index | `[]` | Why it cannot fail | Available |
|---|---|---|---|
| `u64` or `Range<u64>` | none; `get` | — | now |
| a position from `s.find(..)` or `s.char_indices()`, carrying `s`'s brand | total, a place | made only by `s`'s own operations, so in range | with brands (RFC-0291, RFC-0076) and RFC-0279's `Named<'l, T>` and `Index<'l>` |
| a position in a `str.utf8` | total, a place, on a character | the refinement adds the character boundary | with RFC-0202 (section 7a) |

A branded position is RFC-0279's `Index<'l>` for a text: `s.find(..)` returns an `Option<Index<'s>>`, positions are
advanced by checked functions (`p.next_char() -> Option<Index<'s>>`), and `s[p..q]` is then a place with no check.

**Contracts** (RFC-0292) move a failure to a function's boundary and blame its caller:
`fun head(s: &str, n: u64) -> &str expects (n <= s.len()) { s.get(0..n).yolo() }` fails at entry, naming the call.
While RFC-0202's discharger only evaluates, the body still needs `.yolo()`. With a discharger for linear arithmetic
(RFC-0202 section 5), a precondition becomes an assumption of the body and a postcondition such as `find`'s
`ensures |r| (r <= self.len())` a fact at its call, so `s[0..n]` could be accepted as total: a planned extension, not a
rule of this RFC.

**Beyond text.** The rule is proposed to RFC-0011 for every `Index` (an `Index` is a place and total; fallible access is
`get`), and the question it raises for arrays, whose `a[i]` with a `u64` panics in the integrated spec, to RFC-0124.

## 5. Operations

**Reading methods are methods of `str`.** A `String` and a `Box<str>` have them through the conversion of section 2. The
standard library's reading functions take `&str`. Under the rules of section 6, the first version of the read-only methods
is:

| Method | Signature | Returns |
|---|---|---|
| `len`, `is_empty` | `(&self) -> u64`, `(&self) -> boolean` | byte length, emptiness |
| `contains`, `starts_with`, `ends_with` | `(&self, &str) -> boolean` | |
| `find` | `(&self, &str) -> Option<u64>` | byte position (replaces `index_of`) |
| `get`, `get_var` | `(&self, Range<u64>) -> Option<&str>`, `(&var self, ..) -> Option<&var str>` | section 4 |
| `split_once`, `split_at` | `(&self, &str) -> Option<(&str, &str)>`, `(&self, u64) -> Option<(&str, &str)>` | section 4a |
| `strip_prefix`, `strip_suffix` | `(&self, &str) -> Option<&str>` | section 4a |
| `as_bytes` | `(&self) -> &[u8]` | the bytes, borrowing the receiver |
| `chars`, `char_indices`, `bytes` | `(&self) -> ..` | an iteration (the iteration protocol is not yet specified); `chars` decodes UTF-8 and yields U+FFFD for each malformed sequence (section 7a) |
| `is_utf8` | `(&self) -> boolean` | whether the text is valid UTF-8 |
| `to_upper`, `to_lower`, `replace`, `repeat` | `(&self, ..) -> String` | a new text |
| `trim`, `trim_start`, `trim_end` | `(&self) -> String`, later `-> &str` | section 6 |
| `split` | `(&self, &str) -> List<String>`, later borrowed parts | section 6 |

**Changing methods are methods of `String`:** `push(c: Char)`, `push_str(s: &str)`, `insert_str(at: u64, s: &str)`,
`truncate(n: u64)`, `clear`, `reserve`, `capacity`, each through `&var self`. None of them panics: `truncate(n)` with
`n` at or past the length leaves the text as it is, and `insert_str(at, s)` returns an `Option<()>`, `None` with the text
unchanged when `at` is past the length. They do not check characters: `truncate(1)` on `"é"` leaves one byte. `s.push_str(&s)` is a borrow error, since the shared argument is still live when the
exclusive receiver is used (spec `ownership/borrow-checking.md`, two-phase borrows); `s.push_str(&s.clone())` is the
way to append a text to itself. A byte view from `as_bytes()` borrows the receiver, so it also forbids changing or
growing the `String` while it lives.

**Operators.**

- **`+`** *(decided 2026-12-26, language owner)*. `+` on text is stated as implementations of RFC-0011's `Add`, under
  the operand modes this RFC proposes there (RFC-0011, operand modes): an operator's operands follow the declared modes
  of the implementation's method.
  - `extend String: Add<&str>` consumes its left operand and appends to its buffer, so `acc = acc + x` in a loop
    reuses one allocation.
  - `extend &str: Add<&str>` and `extend Box<str>: Add<&str>` borrow the left operand and allocate a new `String`.
    So `"a" + "b"` stays valid.
  - The right operand is declared borrowed in every implementation, so `s1 + s2` with two `String`s borrows `s2`,
    reaching `&str` by section 2's conversion, and consumes `s1` only. Today's programs keep compiling.
  - Both operands are evaluated left to right. `a + b + c` may be compiled as one allocation of the total size, and
    `+` on texts known when the program is compiled may be folded into one literal: the intermediate values cannot be
    observed. A form that never allocates (a value that displays `a` then `b`) is a library function, not `+`.
  - Until RFC-0011 is integrated, `+` on text stays built in, as `==` is, with exactly this behaviour.
- **`+=`** is `push_str`: `extend String: AddAssign<&str>`, `fun add_assign(&var self, rhs: &str)`, appending in place.
  RFC-0011's compound assignment is a separate aspect for this reason.
- **Comparisons are built in, as `==` on `String` is today** (spec `lexical.md`). `==`, `!=`, `<`, `<=`, `>` and `>=`
  accept any two operands of the text types `String`, `&str` and `Box<str>`, in any combination, and compare their bytes,
  ordering them lexicographically; a literal operand is a `&str`, with no allocation. They borrow both operands, as
  RFC-0168's `eq(&self, other: &Self)` and RFC-0062's `cmp` are declared to. When the aspects of RFC-0062 and RFC-0168 exist, these become their implementations for the three types.
- **Hashing, and looking up a `String` key by a `&str`,** wait for RFC-0176 and a borrowed-key aspect; until then a map
  with `String` keys is searched with a `String`. The law they must keep is stated now: equal texts of any of the three
  types hash equally.
- **`Display`.** `str` and `String` implement `Display`, writing their bytes as they are; `&str` and `Box<str>` display through their
  target, so `println("x")` and `println(s)` both print (spec `runtime.md`, `println` is generic over `Display`).

## 6. What works before stored references

References are second-class at first (the first checker, B1, RFC-0067 section 10; the earlier stage B0 was dropped on
2026-12-23): parameters and block-scoped locals, never stored or returned, and captured only through an explicit
list by a closure that does not leave the block (`[s] || s.len()` with `s: &str` is accepted). Text adapts as follows.

| Stage | Literals | `&str` | Methods that return a part |
|---|---|---|---|
| **Today** | `String` | does not exist | return a new `String` |
| **B1** | still `String` in a binding; a literal passed straight to a `&str` parameter is borrowed with no copy | parameters and block-scoped locals | return a new `String` |
| **With origins (RFC-0067, RFC-0122)** | `&str` by default, other types through `FromStringLiteral` (section 3, option D) | stored and returned, with an origin | return a `&str` that borrows the receiver |

So the standard library can move every reading function to `&str` parameters at B1, which removes motivation 1, before the
literal changes type. The literal changes type in one step when static data has an origin.

**The target and the stages** *(review finding 8)*. The table is the implementation's order. The language rules are
the integrated anchors chapter, which already allows `struct View<'a> { text: &('a) str }` and results that borrow a
parameter; the stages say only when the checker accepts them. At B1 no function returns a reference (RFC-0067 section
10), so every method of this RFC that returns a borrow, `deref` and the conversion of section 2, `as_bytes`, `get`, the
borrowed `trim` and `split`, and an iteration that holds its receiver, is available from B2, or earlier only as a
native method of std that the checker trusts. A literal's empty origin needs nothing from the caller, so B1 could
already give a literal kept in a local the type `&str`; the table keeps `String` until B2 so that a literal stored in a
field, which B1 cannot do with a reference, keeps working.

A struct field holds a `String` or a `Box<str>` until stored references exist.

## 7. Is `String` built in?

`String` can be a struct of the standard library that holds a `List<u8>`, and `str` a newtype over `[u8]`: neither
promises anything beyond bytes (section 7a), so no predicate is needed. `Box<str>` is then a `Box<[u8]>` that means
text. Only `str` and literals need the compiler. Proposed as the goal. It changes nothing for users and can wait for a `List` written in Metel
(RFC-0124).

Until then, `String` and `str` are language items (RFC-0249) provided natively, as `List` is. A `Box<str>` has the
representation of a `Box<[u8]>`, a pointer and a byte length. The key `string` names a native
opaque type today, and a lang item is matched against every part of its declaration (spec `attributes/lang-items.md`),
so moving `String` to a struct of the library changes that key's declaration in the same step. New keys: `str` and
`from_string_literal`.

## 7a. Text from the platform *(decided 2026-12-27, language owner; open question 4)*

The operating system does not promise UTF-8: on Unix, file names, environment variables and arguments are any bytes
except zero; on Windows they are 16-bit units that may hold unpaired surrogates; macOS requires UTF-8 for file names
only. Metel's text takes Go's answer: **a text is any bytes**, so it holds all of them without losing anything.

- **File names, environment variables, arguments,** a file's contents and a process's output are `String` and `&str`.
  On Windows the 16-bit names are stored as WTF-8, UTF-8 extended to unpaired surrogates, so converting back is exact.
  No `OsStr` is needed; a `Path` with path operations (`join`, `parent`, `extension`) is a convenience the host
  libraries may add.
- **Slicing** checks bounds only (section 4), and the changing methods of `String` do not check characters
  (section 5).
- **Comparing, hashing, searching, splitting and `+`** are by bytes (section 5), and `Display` writes the bytes.
- **Decoding.** `chars()` and `char_indices()` decode UTF-8 and yield U+FFFD, the replacement character, for each
  malformed sequence, by the Unicode standard's substitution of maximal subparts, as Go and Rust's lossy decoding do.
  `s.is_utf8()` tells beforehand whether any will be replaced.
- **Literals** are UTF-8, since the source is.

**Valid UTF-8 as a type is deferred** to refinement types (RFC-0202 section 2a): `str.utf8`, a refinement of `str`
whose only way in is a checked construction, on which `chars()` never replaces and positions fall on characters. Its
arrival adds a type and changes no program; code that needs valid text then takes `&str.utf8`. Until then, a function
that needs valid text checks `is_utf8()`.

What this costs, compared with Rust's model (alternative 8): a `&str` parameter cannot assume valid text; writing a
text to a terminal or a JSON document may pass malformed bytes on unless it is checked; and an exchange with UTF-16
APIs, JavaScript or the JVM is fallible where the text crosses.

## 8. Change to today's programs

- **Lengths and positions.** `len` counts bytes and returns `u64`, so `fun width(s: String) -> i64 { s.len() }` is now
  an error, even for ASCII text, and needs a cast. `index_of` is renamed `find` and returns an `Option<u64>` byte
  position. `substring(start, end)`, which clamps today, is removed: `s.get(a..b)` returns `None` on an invalid range
  (section 4a), so a migration tool rewrites a clamping call to `get` with an explicit fallback.
  `char_at` goes away; `chars()` iterates. Programs with only ASCII text get the same positions. The spec's string
  method table (`runtime.md`) is rewritten.
- **Kept as they are:** `to_string()` (a new `String`), `repeat(n)` with `n <= 0` giving `""` (now `n: u64`, so a negative
  count is an error at the call), `split` with an empty separator giving the whole text, and `String::join`, whose
  parameters become `(&[&str], &str)`.
- **Literals.** At B1 nothing changes. At the last stage of section 6, a literal bound with `let` and later used where
  a `String` is expected needs `String::from`. The rest compiles unchanged.
- **Parameters.** Reading functions of the standard library change from `String` to `&str` parameters: the string
  methods, `assert_msg` and `panic`'s message, and the path and text parameters of `std::fs` and `std::process`. A call
  that passes a `String` variable, `f(s)`, is then an error, since a value is never borrowed implicitly (section 2); the
  migration tool writes `f(&s)`, after which `s` stays usable. `println` is already generic over `Display` and is
  unchanged.
- **`split` and `chars`** return `List<String>` and `List<Char>` until the iteration protocol (`Iterable`, spec
  `runtime.md`) carries borrowed parts, and iterations from then on; `s.chars()[0]` then needs `s.chars().next()`.

## 9. Deferred to other RFCs *(2026-12-27)*

This RFC is the version to accept now. What waits for another design is that design's, and may change programs when
it lands:

| What | Deferred to | What changes when it lands |
|---|---|---|
| Valid UTF-8 as a type, `str.utf8`, and `str.os` | RFC-0202, section 2a | a type is added; code that needs valid text moves to it |
| `[]` on text that cannot fail, with positions branded to their text | RFC-0279 and brands (RFC-0291, RFC-0076) | `s[p..q]` becomes available beside `get` |
| Contracts that remove checks | RFC-0292, with a stronger discharger (RFC-0202 section 5) | some `get(..).yolo()` can become `[]` |
| Operator operand modes, and `Index` as a total place | RFC-0011 | `+`, `+=` and the comparisons become aspect implementations, with the behaviour of section 5 |
| Indexing of arrays and slices, `a[i]` | RFC-0124, open question 9 | possibly `a.get(i)` in place of a panicking `a[i]` |
| Hashing, and looking up a `String` key by a `&str` | RFC-0176 | a `&str` key lookup becomes possible |
| Mixed-type comparison through aspects | RFC-0062, RFC-0168 | none: section 5's built-in rule becomes their implementation |
| Borrowed parts from `trim` and `split`, and iterations from `chars` and `split` | the second checker stage and the iteration protocol | return types change from `String` and `List` to `&str` and iterations (section 8) |
| A `Path` type, and non-text platform data | the host libraries | `std::fs` may take a `Path` |
| Iteration by grapheme | a library | none |

---

## Prior art

| Language | Owned | Borrowed | Literal | `len` counts | Positions |
|---|---|---|---|---|---|
| **Rust** | `String`, `Box<str>` | `&str` | `&'static str` | bytes | byte offsets; slicing inside a character panics |
| **C++** | `std::string` | `std::string_view`, which can dangle unchecked | `const char[N]` | bytes | byte offsets |
| **Swift** | `String`, copied on write | `Substring`, sharing the storage | any `ExpressibleByStringLiteral` type, `String` by default | characters as a reader sees them | opaque `String.Index` |
| **Go** | `string`, immutable and cheap to copy | the same type | `string` | bytes | byte offsets |
| **Zig** | `[]u8` that the program allocates | `[]const u8` | `*const [N:0]u8`, converting to a slice | bytes | byte offsets |
| **Java, C#, JavaScript** | immutable `String`, garbage-collected | the same | `String` | UTF-16 code units | code units |
| **Python** | `str`, immutable | the same | `str` | Unicode scalar values | scalar values |

This RFC takes Rust's types, Swift's literal aspect and the byte positions of Rust, Go and Zig. Go's single immutable
type needs a copy that costs nothing, which Metel's owned values do not have. UTF-16 positions are a legacy of their
platforms, and positions by scalar value walk the text, as today's `len` does.

---

## Interactions

- **RFC-0124, RFC-0126, metel-core#1292, metel-core#1123.** The sequence answer that this one copies (section 1).
- **RFC-0289.** `Box<str>`.
- **RFC-0172.** Types without a fixed size.
- **RFC-0067, RFC-0122, RFC-0145.** Origins, borrowing stages and static storage (sections 3 and 6).
- **RFC-0080.** `Deref`, for the conversion of section 2.
- **RFC-0062, RFC-0168, RFC-0176.** Equality, order and hash (section 5).
- **RFC-0206.** `String` is `Clone` and not `Copy`. `&str` is `Copy`, as every shared reference is.
- **RFC-0249.** Language items (section 7).
- **RFC-0027.** C strings end with a zero byte. They are a separate type in the library for C.
- **Garbage-collected code** may want a shared text that is cheap to copy. That would be a third type in a library, for
  example an `Rc<str>` (RFC-0074).

## Alternatives considered

1. **One type that is cheap to copy**, with a shared counted text, as in Swift. Programs are simpler. Each copy updates a
   count, the owner of an allocation is not visible, and it would be the only type in the language that works this way.
2. **`&String` for borrowed text.** It needs no new type. It cannot describe a part of a text or the text of a literal
   without an allocation.
3. **Characters as the unit (option B of section 4).** Familiar from today's `String`. Every position costs a walk of the
   text, and a character is still not what a reader sees as one letter, so it buys less than it seems.
4. **A text type per encoding.** Not needed for the language: other encodings are bytes (`List<u8>`) and a library.
5. **One immutable text type, as Go.** `string` is both the owner and the borrow, and copying it shares the bytes. It needs
   shared storage or a garbage collector to make copies cheap, and Metel has neither for owned values.
6. **An unchecked borrowed view, as C++'s `string_view`.** No origin to track; it can outlive its text. Rejected because
   borrowed text must obey the same rules as every other borrow.
7. **Option C of section 3, a rule for `String` only.** Simpler than an aspect, and the first draft's proposal. It leaves
   every other text type without literals.

8. **Valid UTF-8 by default, as Rust** *(considered 2026-12-27)*. `str` would promise valid UTF-8, platform text would
   be separate types (`OsStr`, `Path`), and converting between them would be checked. A `&str` could then assume
   valid text. Not taken for this version: file names that are not UTF-8 would need those types from the start, or
   could not be named until they came, and `std::fs` would change its signatures when they did; with refinement types,
   the guarantee arrives later as `str.utf8` without a break (section 7a).

## Open questions

1. Sections 3 and 4: the proposed options D and A. *Partly decided 2026-12-26:* the aspect is open with a constructor
   that cannot fail, and checking a literal's text waits for comptime (section 3). D and A are taken.
2. *Decided 2026-12-26 (language owner):* the general conversion through `Deref`, at the unsizing positions, for every
   `Deref` type, `&List<T>` to `&[T]` included (section 2).
3. *Decided 2026-12-26:* `u64`, the type of array indices and slice ranges; `len` returns `u64` (section 4).
4. *Decided 2026-12-27 (language owner):* a text is any bytes, so file names, the environment, arguments and data
   from outside are `String` and `&str`; `chars()` yields U+FFFD for a malformed sequence; valid UTF-8 as a type,
   `str.utf8`, is deferred to RFC-0202 (section 7a).
5. *Decided:* `Char` stays a Unicode scalar value (spec `types/primitives.md`); iteration by grapheme is a library's.

## Decision

**Outcome:** *(pending)*
