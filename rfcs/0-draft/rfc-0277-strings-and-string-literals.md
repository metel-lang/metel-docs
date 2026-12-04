---
id: rfc-0277
title: "Strings and String Literals"
date: '2026-12-04'
status: draft
bucket: extended
tracking: 'https://github.com/metel-lang/metel-core/issues/2113'
---

## Summary

This RFC settles what text is in Metel: the owner `String`, a borrowed view `&str`, the type of a string literal, and what
the length of a text counts. It follows the answer for sequences (RFC-0124): `str` is to `String` as `[T]` is to `List<T>`.
Nothing here is accepted or implemented.

## Motivation

There is one text type today, the built-in `String`. It owns its text, and a literal has that type.

1. **Reading consumes.** `println`, `contains`, `starts_with` and other functions take a `String` by value. Under the move
   check this is rejected:

   ```metel
   let t := "abc";
   if (t.contains("b")) { println(t); }
   println(t);                            // error: use of moved value `t`
   ```

   Every function that only reads a text should borrow it, and there is no type for the borrowed text.
2. **A literal is an owned value.** Its text is fixed in the program, and using it twice by value needs a `clone`.
3. **Positions are slow.** `len` and `substring` count Unicode characters, so each call walks the text.
4. **Every program sees the answer.** Changing the type of a literal later changes nearly every example.

---

## 1. The types

| Type | Meaning |
|---|---|
| `String` | Owns a text that can grow |
| `&str` | Borrows a text, or a part of one |
| `&var String` | Can change the text and its length |

A text is always valid UTF-8. `str` is a type without a fixed size, like `[T]` (RFC-0172), and is used behind a reference.
There is no `&var str` in the first version, because changing a character can change the number of bytes.

`&String` converts to `&str` where a `&str` is expected. Methods that only read are methods of `str`, and `String` has them
through the same conversion. Functions of the standard library that only read a text take `&str`.

## 2. Literals

| Option | `let s := "a"` | For | Against |
|---|---|---|---|
| **A. `&str`** | a borrow of text that lives as long as the program | Using a literal twice is free. Says what it is | A field of type `String` needs a conversion. Needs references that can be stored (RFC-0067) |
| **B. `String`** | an owned text, as today | No change | `clone` or a fresh literal for each use. Reading functions take `&"a"` |
| **C. `&str`, and `String` where one is expected** | `&str`. `let s: String := "a"` is an owned text | The common cases need nothing extra | One expression has two types, as a number literal does |

Proposed: C. The conversion applies to the literal itself, and not to a variable that holds one. So an allocation happens
only where a literal is written and a `String` is expected.

An interpolated literal, `"hi ${name}"`, builds a new text and is a `String`.

**Order.** References are only parameters and block-scoped locals at first (RFC-0122). A literal of type `&str` bound to a
local, or returned, needs the next stage and an origin for data that lives as long as the program. Until then a literal
stays a `String`, and the standard library can already move to `&str` parameters. A literal converts there without a
copy.

## 3. Length and positions

| Option | `"héllo".len()` | For | Against |
|---|---|---|---|
| **A. Bytes** | 6 | Constant time. Matches slicing and files | A position can be inside a character |
| **B. Characters** | 5, as today | Looks natural for simple text | Walks the text. A character here is a Unicode scalar value, which is still not what a reader sees as one letter |
| **C. No `len`** | `byte_len()` and `chars().count()` | Nobody has to guess | More to write |

Proposed: A, with slicing by byte positions. Slicing inside a character is an error at run time, as an index out of bounds
is, and a `get` form returns an `Option`. Searching returns byte positions, so a result can be used to slice. `chars()`
gives the characters one by one, and no function finds the character at a number.

## 4. Operations

- `String + &str` gives a `String` and consumes the left side. `&str + &str` is rejected, with a message that suggests an
  interpolation.
- `String` and `&str` have the same equality, order and hash, so a map with `String` keys can be searched with a `&str`.
- `split` gives borrowed parts instead of a list of new texts, once results can borrow from an argument.

## 5. Is `String` built in?

`String` could be a struct of the standard library that contains a `List<u8>` and guarantees that it is valid UTF-8, which
a sealed type can express (RFC-0202). Then only `str` and literals need the compiler. Proposed as the goal. It changes
nothing for users and can wait for a `List` that is written in Metel (RFC-0124 question 6).

---

## Interactions

- **RFC-0124, metel-core#1292.** `List<T>`, `[T]` and `[T; N]`. The two answers should look alike.
- **RFC-0172.** Types without a fixed size.
- **RFC-0067, RFC-0122, RFC-0145.** Stored references, and an origin for data that lives as long as the program.
- **RFC-0206.** `String` is `Clone` and not `Copy`.
- **RFC-0027.** C strings end with a zero byte. They are a separate type in the library for C.
- **Garbage-collected code** may want a shared text that is cheap to copy. That would be a third type in a library.

## Alternatives considered

1. **One type that is cheap to copy**, with a shared counted text, as in Swift. Programs are simpler. Each copy updates a
   count, the owner of an allocation is not visible, and it would be the only type in the language that works this way.
2. **`&String` for borrowed text.** It needs no new type. It cannot describe a part of a text or the text of a literal
   without an allocation.

## Open questions

1. Sections 2 and 3: the proposed options.
2. Does method lookup find the methods of `str` on a `String` by the conversion of section 1, or by `Deref` (RFC-0080)?
3. Is `len` an `i64`, as today, or the type that RFC-0124 chooses for positions?
4. Which types have text with other encodings, for file names and data from outside? Proposed: `List<u8>` and a library.

## Decision

**Outcome:** *(pending)*
