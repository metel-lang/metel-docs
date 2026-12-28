---
sidebar_position: 14
---

# Text

> **Pending** metel-core#2598 the compiler does not yet have `str`, `text_os`, `Box<str>` or `FromStringLiteral`; today's `String` is the only text type, a literal is a `String`, and lengths count Unicode scalar values ([String methods](../runtime.md#string-methods)).

> **Pending** metel-core#848 until anchors are checked across calls, the text operations that return a reference are trusted native operations, and a borrowed result inside an `Option` or tuple is accepted only as a `match` or `if let` scrutinee.

[A text is valid UTF-8](#spec.types.text.the-text-types.legality-1). `String` owns a text that can grow; `str` is the
text itself, an [unsized](sized.md) type used as `&str`, a borrowed text or a part of one, or as `Box<str>`, an owned
text that cannot grow. `str` is to `String` as `[T]` is to `List<T>`. What the operating system gives, which need not
be UTF-8, is [`text_os`](#spec.types.text.platform-text.legality-1), to which a text converts for free. Lengths and
positions count bytes.

## The text types

| Type | Meaning | Representation |
|---|---|---|
| `String` | Owns a text that can grow | a pointer, a length and a capacity |
| `str` | A text; used only behind a pointer | unsized |
| `&str` | Borrows a text, or a part of one | a pointer and a length in bytes |
| `&var String` | Can change the text and its length | a pointer |
| `Box<str>` | Owns a text that cannot grow | a pointer and a length in bytes |

[`str` is unsized](#spec.types.text.the-text-types.legality-1), and a pointer to one carries its length in bytes, which
`len()` reads. [No operation outside the standard library's trusted code produces a `str` that is not valid
UTF-8](#spec.types.text.the-text-types.legality-1): bytes become text only through a [checked
conversion](#spec.types.text.conversions.legality-1).

[A `Box<str>` owns exactly as many bytes as its length](#spec.types.text.the-text-types.legality-2), so the length is
all its release needs. `s.into_boxed()` turns a `String` into one, shrinking the allocation to the length, and
`String::from(b)` takes the allocation back with no copy. An empty `Box<str>` holds no allocation.

[`*b` and `*p` are unsized places](#spec.types.text.the-text-types.legality-3): they may be borrowed, and a part of one
borrows the whole place, but they are never read, moved or assigned as a whole, so `let t := *b` is an error.
`&var str` exists, but the standard library has no method that changes a `str`'s bytes. `String` and `Box<str>` are
`Clone`, each clone holding the same bytes in storage of its own.

<!-- doc-example: skip reason="pending: metel-core#2598 str and Box<str> are not yet implemented" -->
```metel
fun main() {
    var s := String::from("abc");
    s.push_str("def");
    let b: Box<str> := s.into_boxed();      // shrinks to six bytes
    let view: &str := &b;                   // through Deref, no copy
    assert(view.len() == 6);
    let back := String::from(b);            // takes the allocation back
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.text.the-text-types.legality-1}

`str` is the standard type with the lang key `str`, declared `@lang::str struct Str { .. }` with `str` its spelling. It
is a run of bytes that is valid UTF-8, whose length in bytes is not part of the type, and it is
[unsized](sized.md#spec.types.sized.unsized-types.legality-1). A pointer to a `str` carries the number of bytes, a
`u64`, as its [metadata](sized.md#spec.types.sized.pointers-to-unsized-values.legality-2). `String` is the standard type
with the lang key `string`; it owns a text that can grow. Every `str` and every `String` holds valid UTF-8: an
operation outside the standard library that would produce one that does not is not provided, and the trusted code that
produces one without a check keeps the bytes valid. `str` has no `Deinit` of its own, and a `Deinit` for it is an
error. An aspect may be implemented for `str`, with its sized-only methods omitted
([rule](sized.md#spec.types.sized.the-sized-aspect.legality-6)).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="str is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0277](../../../rfcs/3-integrated/rfc-0277-strings-and-string-literals.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: str is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.text.the-text-types.legality-2}

A `Box<str>` owns an allocation of exactly its length in bytes, and its metadata is that length, which never changes.
An empty `Box<str>` holds no allocation. `s.into_boxed()` consumes a `String` and gives a `Box<str>`: when the
capacity exceeds the length, the allocation is shrunk to the length or the bytes are moved to an allocation of that
size, and an empty text frees its buffer. `String::from(b)` consumes a `Box<str>` and gives a `String` that takes over
its allocation with a capacity equal to its length, copying nothing. An allocation that fails, here and in every
operation of this chapter, fails as [`Box::new`'s does](box.md#spec.types.box.the-type.dynamics-1). Dropping a
`Box<str>` drops nothing before its storage is released, and exactly one owner releases an allocation.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="Box<str> is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: Box<str> is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.text.the-text-types.legality-3}

`*p`, for a pointer `p` to a `str`, is an [unsized place](sized.md#spec.types.sized.unsized-places.legality-1): it may
be borrowed, `&*p` and `&var *p`, and a part of it obtained by [`get` or
`get_var`](#spec.types.text.lengths-and-positions.legality-1) borrows the whole place `*p`, so two exclusive parts of
one text conflict whatever their ranges. The rule that an unsized place is not read, copied, moved or assigned as a
whole ([rule](sized.md#spec.types.sized.unsized-places.legality-2)) takes precedence over moving a box's whole target,
so `let t := *b` and `*b = *c` are errors for `b, c: Box<str>`, and over [nested
narrowing](../ownership/partial-moves/narrowing.md): the target is never moved out. A part of a boxed text in a field,
`outer.text.get(0..1)`, borrows the whole place `*outer.text`, so it forbids moving `outer.text` while it lives and
leaves the other fields of `outer` usable. `String: Clone` gives a new `String` with the same bytes; `Box<str>: Clone`
is an implementation of its own that copies the bytes, by the [storage rule](#spec.types.text.the-text-types.legality-2).
`str` is `Discard`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="str is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: str is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Conversions

| From | To | How | Cost |
|---|---|---|---|
| `&String`, `&Box<str>` | `&str` | implicit where a `&str` is expected, [through `Deref`](../ownership/dereference.md#the-conversion-through-deref) | none |
| `&str` | `String` | `String::from(s)` or `s.to_string()` | one allocation and a copy |
| `String` | `Box<str>` | `s.into_boxed()` | may shrink the allocation |
| `Box<str>` | `String` | `String::from(b)` | none |
| `List<u8>` | `String` | `String::from_utf8(bytes)`, a `Result` that gives the bytes back on failure | a check, no copy |
| `&[u8]` | `&str` | `str::from_utf8(b)`, a `Result` | a check |
| `&[u8]` | `String` | `String::from_utf8_lossy(b)`, U+FFFD for each malformed sequence | a copy |
| `String` | `List<u8>` | `s.into_bytes()` | none |
| `&str` | `&[u8]` | `s.as_bytes()` | none |
| `&str` | `&text_os` | implicit where a `&text_os` is expected | none |

[The checked conversions are the only way from bytes to text](#spec.types.text.conversions.legality-1). A view they
return borrows what their argument borrows, so a `&str` made from a local array cannot be returned.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.text.conversions.legality-1}

`String` implements `Deref<Target = str>` and `DerefVar` in the standard library, and `Box<str>` reaches `str` through
`Box`, so the [conversion through
`Deref`](../ownership/dereference.md#spec.ownership.dereference.the-conversion-through-deref.legality-1) takes a
`&String` or a `&Box<str>` to `&str`, and a `&var String` to `&var str`, where one is expected.
`String::from_utf8(bytes: List<u8>) -> Result<String, ..>` and `str::from_utf8(b: &[u8]) -> Result<&str, ..>` check
that the bytes are valid UTF-8; the error of `from_utf8` gives the list back. `String::from_utf8_lossy(b: &[u8]) ->
String` replaces each malformed sequence by U+FFFD. `String::from_utf8` and `into_bytes` hand the allocation over with
its length and capacity. `str::from_utf8` and `as_bytes` return a view that borrows what their argument or receiver
borrows ([elision](anchors.md)). A conversion from bytes to text without the check exists only inside the standard
library.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="str is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: str is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Platform text

> **Pending** metel-core#2598 `text_os` is a temporary spelling: under [refinement types](https://github.com/metel-lang/metel-docs/blob/main/rfcs/0-draft/rfc-0202-refinement-types.md) (RFC-0202) platform text becomes the refinement `text.os` of a base `text`, with `str` an alias of `text.utf8`.

The operating system does not promise UTF-8: on Unix, file names, environment variables and arguments are any bytes
except zero, and on Windows they are 16-bit units that may hold unpaired surrogates. [`text_os` is what the system can
name](#spec.types.text.platform-text.legality-1): any bytes on Unix, and on Windows the 16-bit units stored as WTF-8,
UTF-8 extended to unpaired surrogates, so a name read from the system converts back exactly. Its owned form is
`Box<text_os>`.

[`str` implements `Deref<Target = text_os>`](#spec.types.text.platform-text.legality-2), so a text is a platform text
for free and `read_to_string("a.txt")` and `read_to_string(&name)`, with `name: String`, both compile. The other way
is checked: `to_str()` gives an `Option<&str>`, and `to_string_lossy()` replaces what is not UTF-8.

| Operation | Signature | Notes |
|---|---|---|
| from a text | `&str` where a `&text_os` is expected | free |
| `to_str` | `(&self) -> Option<&str>` | `None` when it is not valid UTF-8; borrows the receiver |
| `to_string_lossy` | `(&self) -> String` | U+FFFD for each malformed sequence or unpaired surrogate |
| `as_bytes` | `(&self) -> &[u8]` | on Windows, the WTF-8 bytes, for inspection within the process |
| `len`, `==`, `Display` | | bytes; `Display` writes `to_string_lossy()` |
| `s.into_os()` | `(String) -> Box<text_os>` | no copy beyond `into_boxed`'s shrinking |
| `Box<text_os>::from(t)` | `(&str) -> Box<text_os>` | a copy |

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.text.platform-text.legality-1}

`text_os` is a native unsized type with the lang key `text_os`: a run of bytes whose length is its metadata, as for
`str`. It is spelled `text_os`, a name of its own until refinement types can express it. On Windows its bytes are WTF-8. `Box<text_os>` follows the storage, metadata and drop rules of `Box<str>`
([rule](#spec.types.text.the-text-types.legality-2)). `text_os` does not implement `FromStringLiteral`;
`Box<text_os>` does ([rule](#spec.types.text.string-literals.legality-1)).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="text_os is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0277](../../../rfcs/3-integrated/rfc-0277-strings-and-string-literals.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: text_os is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.text.platform-text.legality-2}

`str` implements `Deref<Target = text_os>` in the standard library, so the [conversion through
`Deref`](../ownership/dereference.md#spec.ownership.dereference.the-conversion-through-deref.legality-1) takes a
`&str`, a `&String` or a `&Box<str>` to `&text_os` where one is expected, carrying the loan it starts from. `to_str` and
`as_bytes` return views that borrow the receiver. `Display` on a `text_os` writes `to_string_lossy()`. The host
functions take and give platform text with these signatures: `std::process::args() -> List<Box<text_os>>`;
`std::process::run(command: &text_os, args: &[Box<text_os>]) -> Result<ProcessOutput, OsError>`, with
`ProcessOutput { status: i64, stdout: List<u8>, stderr: List<u8> }`; `std::env::get(name: &text_os) ->
Option<Box<text_os>>`; `std::env::vars() -> List<EnvVar>`, with `EnvVar { name: Box<text_os>, value: Box<text_os> }`;
`std::fs::read_dir(path: &text_os) -> Result<List<Box<text_os>>, OsError>`, each entry the directory's path joined with
the entry's name; `std::fs::read_to_string(path: &text_os) -> Result<String, OsError>`, an error for a file that is not
valid UTF-8; `std::fs::read_bytes(path: &text_os) -> Result<List<u8>, OsError>`; and every other `std::fs` function
takes its path as `&text_os` and its text, as in `write_string(path, s)` and `append_string(path, s)`, as `&str`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="text_os is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: text_os is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.types.text.platform-text.dynamics-1}

A zero byte in a `text_os` is checked when it is passed to the system: an operation that returns a `Result` gives an
error, `exists` gives `false`, and `std::env::get` gives `None`. No standard API writes the WTF-8 bytes of a Windows
`text_os` out of the process or reads them back as a platform text.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="text_os is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: text_os is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Lengths and positions

[`len()` counts bytes and returns `u64`](#spec.types.text.lengths-and-positions.legality-1), the type of array indices,
so a position can index `as_bytes()`. Searching returns byte positions. [The part between two positions is
`s.get(a..b)`, an `Option<&str>`](#spec.types.text.lengths-and-positions.legality-1), `None` when the range is out of
bounds or cuts a character, so a part is always valid UTF-8. `chars()` and `char_indices()` iterate; no function finds
the character at a number.

[Text is indexed by ranges, not by integers](#spec.types.text.lengths-and-positions.legality-2): `&s[a..b]` and
`&var s[a..b]` are places, through [`SliceIndex<str>`](arrays.md#spec.types.indexing.legality-1) as every index is,
and the program panics where `s.get(a..b)` returns `None`; `s[i]` is an error, since a byte is not a character. A
`String` reaches its text's ranges through `Deref`, `&name[0..3]`. Slicing that follows a search uses the operations
that cannot fail, `split_once`, `strip_prefix`, `strip_suffix`, `split_at`, `trim`, `split` and `lines`, and `get` is
the form of a range that cannot fail.

> **Pending** metel-core#2606 range indexing of text is not yet implemented.

<!-- doc-example: skip reason="pending: metel-core#2598 str is not yet implemented" -->
```metel
fun main() {
    let s := "héllo";
    assert(s.len() == 6);                    // é is two bytes
    assert(s.get(0..1).yolo() == "h");
    assert(s.get(1..2).is_none());           // 2 is inside é
    assert(s.get(1..3).yolo() == "é");
    assert(&s[1..3] == "é");                 // `&s[1..2]` panics: 2 is inside é
    assert(&s[6..6] == "");                  // the empty text at the end
    match (s.strip_prefix("hé")) {
        Some { value } => assert(value == "llo"),
        None => assert(false),
    }
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.text.lengths-and-positions.legality-1}

`len(&self) -> u64` is the number of bytes. A position `i` of a text of length `n` is a character boundary when `i` is
`0`, `n`, or less than `n` with the byte at `i` not a UTF-8 continuation byte. A range `a..b` is valid for the text
when `a <= b <= n` and both `a` and `b` are character boundaries. `get` and `get_var`, generic over
[`SliceIndex<str>`](arrays.md#spec.types.indexing.legality-1) whose one std implementation is `Range<u64>`, give the
part `a..b`, a `&str` or `&var str`, for a valid range and `None` otherwise; each result borrows the receiver. `is_char_boundary(&self, i: u64) -> boolean` is whether `i` is a character boundary,
so it is `false` for `i > n`. `find` returns the byte position of the first occurrence, a character boundary.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="str is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0277](../../../rfcs/3-integrated/rfc-0277-strings-and-string-literals.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: str is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.text.lengths-and-positions.legality-2}

`[]` applied to a `str` place, or through the chain of a `String` or a `Box<str>`, takes a key whose type implements
`SliceIndex<str>`, std's being `Range<u64>`, and is that [index](arrays.md#spec.types.indexing.legality-2): it panics where `get` returns `None`. With an
index of an integer type it is an error. A `str` range is unsized, so it cannot be assigned as a whole. `split_once(&self, sep: &str) -> Option<(&str, &str)>`, `split_at(&self, i: u64) -> Option<(&str, &str)>`,
`strip_prefix(&self, p: &str) -> Option<&str>` and `strip_suffix(&self, p: &str) -> Option<&str>` never panic, nor do
`trim`, `split` and `lines`; the parts of the first four borrow the receiver.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="str is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0124](../../../rfcs/3-integrated/rfc-0124-sequence-types-fixed-arrays-slices-and-the-growable-list.md), [rfc-0277](../../../rfcs/3-integrated/rfc-0277-strings-and-string-literals.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: str is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## String literals

[A string literal takes the text type its context expects](#spec.types.text.string-literals.legality-2), among the
types that implement `FromStringLiteral`, and is a `&str` when nothing chooses, as an unsuffixed integer literal is an
`i64`. `let s := "a"` is a `&str`; `let s: String := "a"` and `User(name = "ada")`, with a `String` field, are owned
texts. Only the literal itself converts: a variable that holds a `&str` is not a `String`.

```text
@lang::from_string_literal
aspect FromStringLiteral requires Sized {
    fun from_literal(text: &str) -> Self;
}
```

[`from_literal` cannot fail](#spec.types.text.string-literals.legality-1): it returns a `Self` for every text, and a type
that must reject some texts, such as a C string, does not implement it. [Only a literal calls
it](#spec.types.text.string-literals.legality-3), so its argument is always a literal's text.

[A literal's text borrows from nothing](#spec.types.text.string-literals.legality-4): it lives as long as the program,
its borrow holds no loan, and it satisfies every anchor, so `struct Banner { title: &str }` takes a literal and `fun
banner<'a>() -> &('a) str { "ready" }` returns one through an anchor its caller chooses.

[For `&str`, `String`, `Box<str>` and `Box<text_os>` the compiler builds the value
itself](#spec.types.text.string-literals.dynamics-1): a `&str` points at static data, and the owned types hold a
copy made each time the literal is evaluated, so their literals are constant operations.

<!-- doc-example: skip reason="pending: metel-core#2598 FromStringLiteral is not yet implemented" -->
```metel
struct User { name: String }

fun main() {
    let u := User(name = "ada");          // the literal becomes a String here
    let greeting := "hello";              // &str
    let v := User(name = String::from(greeting));
    match (u.name) {
        "ada" => println("found"),
        _ => println("other"),
    }
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.text.string-literals.legality-1}

`FromStringLiteral` is the aspect with the lang key `from_string_literal`, declared by the standard library with the
single method `fun from_literal(text: &str) -> Self`. It requires `Sized`. An implementation returns a `Self` for every
text; a panic in it is a bug of that implementation. `&str`, `String`, `Box<str>` and `Box<text_os>` implement it in
the standard library, and any type may. For an implementation other than `&str`'s, `text` borrows from the method's
own parameter anchor, so the result cannot keep it.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="FromStringLiteral is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0277](../../../rfcs/3-integrated/rfc-0277-strings-and-string-literals.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: FromStringLiteral is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.text.string-literals.legality-2}

A string literal without placeholders has the type its context supplies, found by unification within the declaration
as for an [unsuffixed number literal](primitives.md#spec.types.sized-numeric-types.legality-3), among the types that
implement `FromStringLiteral`, and `&str` when nothing chooses. The bound is checked after the type is chosen. Where
the expected type is a reference `&U` that `&str` reaches by the [conversion through
`Deref`](../ownership/dereference.md#spec.ownership.dereference.the-conversion-through-deref.legality-1), such as
`&text_os`, and `&U` does not implement `FromStringLiteral`, the literal is a `&str` and then converts, so
`read_to_string("a.txt")` compiles. A
literal of a type `T: FromStringLiteral` in generic code is `T::from_literal(text)` through `T`'s evidence. The text is
the literal after its escapes are [decoded](../lexical.md). A literal with a placeholder is an interpolation, of type
`String`, built by appending each fragment and the `Display` text of each placeholder in order, left to right.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="FromStringLiteral is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: FromStringLiteral is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.text.string-literals.legality-3}

Only a string literal calls `from_literal`. A call of it written in a program, `T::from_literal(s)`, is an error, and
so is naming it as a value. A string literal pattern matches a scrutinee of type `String`, `&str` or `Box<str>`, or a
reference to one, when their bytes are equal; a type that only implements `FromStringLiteral` has no string literal
patterns. For a scrutinee that reaches a `str` place, through `&str`, `Box<str>` or [reference
peeling](../expressions/patterns/matching-through-a-reference.md#spec.expressions.pattern-matching.matching-through-a-reference.legality-2),
the pattern is checked against the text type and compares the bytes of the place where they lie, without reading the
unsized place as a whole; this takes precedence over checking against the peeled type `str` and over comparing a fully
dereferenced value.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="FromStringLiteral is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: FromStringLiteral is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.text.string-literals.legality-4}

The text of a string literal lies in read-only storage the compiler provides, which lives as long as the program. A
borrow of it has an empty origin: it holds no loan, no loan's end invalidates it, and it satisfies every anchor. An
anchor parameter of a function that appears in its result and in no parameter type stands for no loan
([rule](../ownership/borrow-checking.md#spec.ownership.borrow-checking.outlives.legality-2)), so a value returned
through it must borrow from nothing. At a call such an anchor is chosen by the use of the result, as any anchor is, and
when no use constrains it the result holds no loan; a function named as a value fixes it where it is named
([rule](../functions/first-class-functions.md#spec.functions.first-class-functions.legality-11)). A field's elided
anchor borrows from nothing.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="FromStringLiteral is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0277](../../../rfcs/3-integrated/rfc-0277-strings-and-string-literals.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: FromStringLiteral is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.types.text.string-literals.dynamics-1}

A literal of type `&str`, `String`, `Box<str>` or `Box<text_os>`, written directly or reached through a type
parameter's evidence, is built by the compiler instead of a call of `from_literal`: a `&str` points at the static
text, and a `String`, `Box<str>` or `Box<text_os>` holds a copy in storage of its own, made each time the literal is
evaluated, with no allocation for the empty text. Such a literal is a [constant
operation](../declarations/variables/constants.md#spec.declarations.variables.constants.legality-3); a literal of any
other type is a call of `from_literal`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="FromStringLiteral is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: FromStringLiteral is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Operations

[Reading methods are methods of `str`](#spec.types.text.operations.dynamics-1), which a `String` and a `Box<str>`
reach through `Deref`; the standard library's reading functions take `&str`.

| Method | Signature | Returns |
|---|---|---|
| `len`, `is_empty` | `(&self) -> u64`, `(&self) -> boolean` | byte length, emptiness |
| `contains`, `starts_with`, `ends_with` | `(&self, &str) -> boolean` | |
| `find` | `(&self, &str) -> Option<u64>` | byte position of the first occurrence |
| `get`, `get_var` | `<I: SliceIndex<str>>(&self, I) -> Option<&I::Output>`, and `&var` likewise; std's key is `Range<u64>`, giving `&str` | the part, or `None` |
| `is_char_boundary` | `(&self, u64) -> boolean` | whether a position is a character boundary |
| `split_once`, `split_at` | `(&self, &str) -> Option<(&str, &str)>`, `(&self, u64) -> Option<(&str, &str)>` | the parts around a separator or a position |
| `strip_prefix`, `strip_suffix` | `(&self, &str) -> Option<&str>` | the rest, or `None` |
| `as_bytes` | `(&self) -> &[u8]` | the bytes |
| `chars`, `char_indices`, `bytes` | `(&self) -> List<..>` | the characters, with byte positions, or the bytes |
| `to_upper`, `to_lower`, `replace`, `repeat` | `(&self, ..) -> String` | a new text |
| `trim`, `trim_start`, `trim_end` | `(&self) -> String` | whitespace removed |
| `split` | `(&self, &str) -> List<String>` | the parts; an empty separator gives the whole text |
| `lines` | `(&self) -> List<String>` | the lines, without their line ends |

[Changing methods are methods of `String`](#spec.types.text.operations.dynamics-2), through `&var self`: `push(c:
Char)`, `push_str(s: &str)`, `insert_str(at: u64, s: &str) -> Option<()>`, `truncate(n: u64)`, `clear`, `reserve` and
`capacity`. None panics on a position. `s.push_str(&s)` is a borrow error; `s.push_str(&s.clone())` appends a text to
itself.

[`+` on text gives a `String`](#spec.types.text.operations.legality-1). A `String` on the left is consumed and its
buffer reused, so `acc = acc + x` in a loop reuses one allocation; a `&str`, `&String` or `Box<str>` on the left is
read, and a new `String` is allocated. The right operand is always borrowed, so `s1 + s2` with two `String`s consumes
only `s1`. `+=` is `push_str`. [Comparisons are built in](#spec.types.text.operations.legality-2): `==`, `!=`, `<`,
`<=`, `>` and `>=` take any two of `String`, `&str` and `Box<str>` and compare their bytes.

<details>
<summary>Formal rules</summary>

##### Dynamic Semantics {#spec.types.text.operations.dynamics-1}

The reading methods are declared on `str` with the signatures of the table above. `contains`, `starts_with`,
`ends_with`, `find`, `split_once`, `strip_prefix`, `strip_suffix` and `split` compare bytes. `chars` yields the Unicode
scalar values in order, `char_indices` each with its byte position, and `bytes` the bytes. `repeat(n: u64)` with `n ==
0` gives `""`. `split` with an empty separator gives a list holding the whole text. `to_string()` on a `str` or a
`String` is a new `String` with the same bytes. `str` and `String` implement `Display`, writing their text; `&str` and
`Box<str>` display through their target.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="str is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: str is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.types.text.operations.dynamics-2}

`truncate(n)` with `n` at or past the length leaves the text unchanged, and with `n` inside a character truncates at the
character boundary before `n`. `insert_str(at, s)` returns `None`, leaving the text unchanged, when `at` is not a
character boundary, and `Some(value = ())` after inserting otherwise. `push`, `push_str`, `insert_str` and `reserve` may
reallocate. A byte view from `as_bytes()` borrows the receiver, so it forbids changing the `String` while it lives.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="str is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: str is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.text.operations.legality-1}

`+` applies when the left operand is a `String`, a `&str`, a `&String` or a `Box<str>` and the right operand is one of
these or a string literal, and its result is a `String`. A `String` on the left is moved and its buffer appended to; a
`&str`, `&String` or `Box<str>` on the left is read and a new `String` allocated. The right operand is read in place
and never moved: a `String` or `Box<str>` place is borrowed as a receiver is, a `&String` converts to `&str` through
`Deref`, and a literal is a `&str`. Both operands are evaluated left to right. `a + b + c` may be evaluated as one
allocation of the total size when that is not observable: only when every operand after the first is a literal, a
local, or a field path of one that dereferences only references and `OwnsTarget` owners, since evaluating these runs no
code that an earlier allocation failure would have prevented. `+` on texts known when the program is compiled may be
folded into one literal. `s += t`, for `s: String`, is `s.push_str(t)`, with `t` read as
the right operand of `+` is.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="str is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0277](../../../rfcs/3-integrated/rfc-0277-strings-and-string-literals.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: str is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.text.operations.legality-2}

`==`, `!=`, `<`, `<=`, `>` and `>=` accept any two operands of the types `String`, `&str` and `Box<str>`, in any
combination, a literal operand being a `&str`. They borrow both operands, compare their bytes, and order them
lexicographically by byte. This takes precedence over the [rule that `==` takes two operands of one
type](../lexical.md#spec.lexical.operators.legality-1) for these types. Texts that compare equal, of any of the three
types, hash equally.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="str is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: str is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>
