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

## Summary

This RFC settles what text is in Metel:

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

A text is always valid UTF-8. No safe operation produces a `str` that is not.

`Box<str>` is this RFC's *(moved from RFC-0289 section 6, 2026-12-26)*: its construction (`s.into_boxed()`, section 2), its
metadata (the length in bytes, which never changes and covers valid UTF-8 only) and its drop, which drops nothing
before the storage is released. RFC-0289 gives the owning-pointer contract it uses.

`&var str` exists, as an exclusive borrow of any unsized place does (RFC-0172 section 4), but std offers no method that
changes a `str`'s bytes in the first version: changing a character can change its number of bytes, and the operations
that keep the length (ASCII case changes) can come later. *(Amended 2026-12-25, RFC-0172 review.)*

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

- `str` is a text in UTF-8 whose length in bytes is not part of the type. It is unsized in RFC-0172's sense (section
  1c there), and it is the lang item `str` (RFC-0249).
- A pointer to a `str` carries the number of bytes, a `u64`, as its metadata (RFC-0172 section 3b); `len()` reads it.
- `*p`, for a pointer `p` to a `str`, is a place: it may be borrowed, `&*p`, `&var *p`, and sliced: a byte range of a
  `str` place is a place of type `str`, with section 4's check below that both ends fall on character boundaries. A
  borrow of a byte range borrows the whole indexed place, as an index does
  (`spec.ownership.borrow-checking.places-and-loans.legality-2`).
- `str` has no `Deinit` of its own, and a `Deinit` for it is an error; dropping a `Box<str>` drops nothing before the
  storage is released (RFC-0289 section 6).
- An aspect may be implemented for `str` (`extend str: Show`), since an aspect's `Self` starts without `Sized`
  (RFC-0172 section 2d); its sized-only methods are omitted.
- `&String` to `&str` is not an unsizing conversion: the target is a different value (RFC-0172 section 5f). Whether it
  is a rule of its own or the general conversion through `Deref` is open question 2.
- Integration adds `str` to RFC-0172's lang keys and the `str` metadata row, and `spec.types.primitives`' `u64` ranges
  index a `str` place as they index a `[T]` place.

## 2. Conversions

| From | To | How | Cost |
|---|---|---|---|
| `&String` | `&str` | implicit where a `&str` is expected | none |
| `&str` | `String` | `String::from(s)` or `s.to_string()` | one allocation and a copy |
| `String` | `Box<str>` | `s.into_boxed()` | may shrink the allocation |
| `Box<str>` | `String` | `String::from(b)` | none |
| literal | `&str` | its type | none |
| literal | `String` | where a `String` is expected | one allocation |
| `List<u8>` | `String` | `String::from_utf8(bytes)`, a `Result` | a check, no copy |
| `&str` | `&[u8]` | `s.as_bytes()` | none |

The conversion from `&String` to `&str` is the only implicit one between variables. Whether it is a rule of its own or the
general conversion through `Deref` (RFC-0080) is open question 2.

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
aspect FromStringLiteral {
    fun from_literal(text: &str) -> Self;      // illustrative; `text` lives as long as the program
}
```

`String`, `Box<str>` and `&str` implement it in `std::core`. The conversion applies to the literal itself, and not to a
variable that holds one. So an allocation happens only where a literal is written and an owning type is expected:

```metel
struct User { name: String }

let u := User(name = "ada");          // the literal becomes a String here
let greeting := "hello";              // &str
let v := User(name = greeting);       // error: expected String, found &str; write String::from(greeting)
```

Where two types are possible and nothing chooses, the literal is a `&str`, as an integer literal is an `i64`. A type that
needs its text checked (a C string must not contain a zero byte) can reject a literal when the program is compiled, once
comptime exists (RFC-0132); until then `from_literal` runs when the literal is evaluated.

An interpolated literal, `"hi ${name}"`, builds a new text and is a `String`.

The text of a literal lives as long as the program, in static storage (RFC-0145). Its borrow has the origin of static data
(RFC-0067). Section 6 says what is allowed before that origin exists.

## 4. Length and positions

| Option | `"héllo".len()` | For | Against |
|---|---|---|---|
| **A. Bytes** | 6 | Constant time. Matches slicing and files | A position can be inside a character |
| **B. Characters** | 5, as today | Looks natural for simple text | Walks the text. A character here is a Unicode scalar value, which is still not what a reader sees as one letter |
| **C. No `len`** | `byte_len()` and `chars().count()` | Nobody has to guess | More to write |
| **D. Opaque positions** | 6, but a position is its own type, made only by searching or iterating | A position is never inside a character, so slicing cannot fail on one | No `s[3..7]`; positions from one text are not checked against another; unfamiliar |

Proposed: A, with slicing by byte positions. D is Swift's `String.Index`; it removes the slicing panic, at the price of
arithmetic on positions, which parsers and formats use constantly. A library can offer checked positions over A.

- `&s[a..b]` is the part of `s` between byte positions `a` and `b`, a `&str`; `s[a..b]` is the place, of type `str`
  (RFC-0172 section 4). A position inside a character, or past the
  end, panics as an index out of bounds does. `s.get(a..b)` returns an `Option<&str>` instead.
- Searching returns byte positions, so a result can be used to slice.
- `chars()` gives the characters one by one, and `char_indices()` gives each with its byte position. There is no function
  that finds the character at a number, because that has to walk the text.
- Positions have the type that array indices have (`u64` today, spec `types/primitives.md`), so a position can index
  `as_bytes()`. `len` returns the same type. Open question 3.

## 5. Operations

**Reading methods are methods of `str`.** A `String` and a `Box<str>` have them through the conversion of section 2. The
standard library's reading functions take `&str`. Under the rules of section 6, the first version of the read-only methods
is:

| Method | Signature | Returns |
|---|---|---|
| `len`, `is_empty` | `(&self) -> u64`, `(&self) -> boolean` | byte length, emptiness |
| `contains`, `starts_with`, `ends_with` | `(&self, &str) -> boolean` | |
| `find` | `(&self, &str) -> Option<u64>` | byte position (replaces `index_of`) |
| `chars`, `char_indices`, `bytes` | `(&self) -> ..` | an iteration (the iteration protocol is not yet specified) |
| `to_upper`, `to_lower`, `replace`, `repeat` | `(&self, ..) -> String` | a new text |
| `trim`, `trim_start`, `trim_end` | `(&self) -> String`, later `-> &str` | section 6 |
| `split` | `(&self, &str) -> List<String>`, later borrowed parts | section 6 |

**Changing methods are methods of `String`:** `push(c: Char)`, `push_str(s: &str)`, `insert_str`, `truncate`, `clear`,
`reserve`, `capacity`, each through `&var self`.

**Operators.**

- `String + &str` gives a `String` and consumes the left side. `&str + &str` is rejected, with a message that suggests an
  interpolation.
- `String`, `&str` and `Box<str>` compare equal, order and hash as their bytes do, so a map with `String` keys can be
  searched with a `&str`. `==` on `String` is built in today (spec `lexical.md`); mixed operands, order and hash need the
  aspects of RFC-0062, RFC-0168 and RFC-0176, which do not exist yet (GAP-DECLARATIONS-003).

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

A struct field holds a `String` or a `Box<str>` until stored references exist.

## 7. Is `String` built in?

`String` can be a struct of the standard library that holds a `List<u8>` and keeps it valid UTF-8, which a sealed type can
express (RFC-0202). `Box<str>` is then a `Box<[u8]>` with the same guarantee. Only `str`, literals and the slicing
check need the compiler. Proposed as the goal. It changes nothing for users and can wait for a `List` written in Metel
(RFC-0124).

Until then, `String` and `str` are language items (RFC-0249) provided natively, as `List` is.

## 8. Change to today's programs

- **Lengths and positions.** `len`, `index_of` and `substring` change from characters to bytes, and `char_at` goes away.
  Programs with only ASCII text get the same numbers. Others change, without an error. The spec's string method table
  (`runtime.md`) is rewritten.
- **Literals.** At B1 nothing changes. At the last stage of section 6, a literal bound with `let` and later used where
  a `String` is expected needs `String::from`. The rest compiles unchanged.
- **Parameters.** Functions of the standard library change from `String` to `&str` parameters. Passing a `String` variable
  then borrows it instead of moving it, which only accepts more programs. Passing `&s` is the same.
- **`split` and `chars`** return iterations instead of arrays, once the iteration protocol exists.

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

## Open questions

1. Sections 3 and 4: the proposed options D and A. Is the literal aspect's check of its text (section 3) done at compile
   time from the start, or only once comptime exists?
2. Is the conversion from `&String` to `&str` its own rule, or the general one through `Deref` (RFC-0080)? The same
   question exists for `&List<T>` and `&[T]`: RFC-0172 adds no implicit conversion there, and its section 6 migration
   keeps `.as_slice()` calls, which an implicit conversion through `Deref` would let a tool drop.
3. Is a position a `u64`, as array indices are, or the type that RFC-0124 chooses for positions? `len` returns an `i64`
   today.
4. Which types hold file names and data from outside that may not be UTF-8? Proposed: `List<u8>` and a library type.
5. Does `Char` stay a Unicode scalar value, and is iteration by grapheme left to a library?

## Decision

**Outcome:** *(pending)*
