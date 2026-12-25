---
id: rfc-0172
title: "Sized and Unsized Kinds, and a Generalized Unsizing Coercion"
date: '2026-10-01'
status: under-review
bucket: extended
updated: '2026-12-25'
tracking: 'https://github.com/metel-lang/metel-core/issues/2452'
---

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15)

> **Rewritten 2026-12-25 (language owner).** The first version (2026-10-01) made `[T]` the only unsized type, allowed it
> only behind a closed list of pointer kinds (`&`, `&var`, the refused `@a T`), left generic parameters always sized and
> waited for RFC-0124's open question 2. Since then `Box<T>` (RFC-0289) replaced `@a T`, RFC-0277 made `str` unsized,
> RFC-0274 section 8 made existentials that hold their value unsized, and RFC-0067 desugars `&[T]` to `Ref<[T]>`. Each
> needs more than the first version gave. The language owner decided on 2026-12-25:
>
> 1. RFC-0124's open question 2 takes option (a): `[T]` is unsized, and a slice is `&[T]` or `&var [T]`.
> 2. The unsized types are a closed built-in list, `[T]`, `str` and the existentials of RFC-0274 section 8, stated as
>    one kind so that the list can grow.
> 3. Generic parameters are sized unless declared `unsized T`.
> 4. Which pointer types may point to an unsized value, and convert to one, is a std aspect, not a list of types.
>
> The rest follows from these: one unsizing conversion with two cases, the rules for unsized places, and pointer
> metadata kept internal. The implementation analysis of the first version (`unify()` and the guard that rejects a
> dynamic array where a sized one is expected) is dropped: the rewrite pipeline replaces that code.

## Summary

A type is **sized** when its size is known from the type. Three kinds of type are **unsized**: `[T]`, a run of `T`s
whose length a value carries; `str`, a text (RFC-0277); and an existential that holds its hidden value by value, such
as `Dyn<A>` (RFC-0274 section 8). An unsized type is used behind a pointer: `&[T]`, `&var [T]`, `&str`, `Box<str>`,
`Box<Dyn<Shape>>`. The pointer carries what the type leaves out, the length or the evidence.

Generic parameters are sized by default; `unsized T` lets a parameter be instantiated with an unsized type. A std
pointer type that may point to an unsized value implements the marker aspect `CoerceUnsized`, and one conversion,
**unsizing**, turns `P<[T; N]>` into `P<[T]>` and `P<C>` into `P<exists<T: A> T>` for every such pointer type `P`.

Nothing here is accepted or implemented. Syntax not already in the spec is illustrative.

---

## Motivation

1. **Four RFCs rest on unsized types that are not defined.** RFC-0067 desugars `&[T]` to `Ref<[T]>` and `&str` to
   `Ref<str>` and declares `Ref<'a, T: ?Sized>`. RFC-0277 lists `str` as unsized. RFC-0274 section 8 makes `Dyn<A>`
   unsized and has packing be "RFC-0172's general unsizing coercion". RFC-0289 section 6 gives `Box<[T]>`, `Box<str>`
   and `Box<Dyn<A>>` and converts to them by the same rule. None of them says what an unsized type may do.
2. **The spec still describes `[T]` as a value.** It is a `Copy` view that carries no borrow
   (`spec.types.arrays`), the interim model RFC-0124's open question 2 adopted on 2026-09-29 until anchors existed.
   Anchors are integrated (RFC-0067, RFC-0303), so the interim can end: a slice is a reference, checked as every
   reference is.
3. **One model for three types.** Slices, texts and owned objects are the same shape: a value whose size only the
   pointer knows. One rule for them keeps one spelling for each (`&[T]`, `&str`, `&Dyn<A>`, `Box<..>` of each) and no
   rule per pointer type.

---

## 1. Sized and unsized types

**1a. Unsized types.** These types are unsized:

- `[T]`, for a sized `T`: a run of `T`s. The run's length is not part of the type.
- `str`: a text in UTF-8 (RFC-0277). Its length in bytes is not part of the type.
- `exists<T: B> Body` when `Body` holds `T` by value, directly or in a field (RFC-0274 section 8 rule 1), and so
  `Dyn<A>`.

Every other type is sized when its parts are: a primitive, a reference or other pointer, a function type, a struct,
enum, tuple or record whose fields are sized, `[T; N]` for a sized `T`, and a type parameter not declared `unsized`
(section 2).

**1b. No other unsized type.** A struct, enum, tuple, record or array that holds an unsized type by value is an error at
its declaration, so `struct Packet { id: u64, body: [u8] }` is rejected. Holding one behind a pointer is allowed:
`struct Packet { id: u64, body: Box<[u8]> }`. A user-defined unsized type, a struct whose last field is unsized, is
not part of this RFC (open question 3).

**1c. Where an unsized type may be written.** An unsized type, or an `unsized` parameter, may be written:

- as the target of a pointer type: `&[T]`, `&var str`, `Box<Dyn<A>>`, `Ref<'a, U>` with `U` unsized;
- as the argument of a type parameter declared `unsized` (section 2), and as an associated type declared `unsized`;
- in a type alias, which is expanded where it is used (`type Dyn<A> := exists<T: A> T`);
- as the type of a place reached through a pointer (section 4).

It may not be the type of a local, a parameter, a result, a field, an element, a capture by value or a value
expression. Each is an error where the type is written.

## 2. Generic parameters

**2a. Sized by default.** A type parameter is sized: it can be instantiated only with a sized type, and in its body a
value of that type may be held, passed, returned and moved. This is every parameter written today, so no program
changes.

**2b. `unsized T`.** A parameter declared `unsized` may also be instantiated with an unsized type:

```metel
@lang::ref pub copy struct Ref<'a, unsized T> { ptr: *const T }
fun area_of<unsized S: Shape>(s: &S) -> f64 { s.area() }
```

In the body, `T` follows section 1c: it may be written only where an unsized type may be, so `fun f<unsized T>(x: T)`
is an error at `x`. The word extends the existing prefix of a generic parameter:

```text
GenericParam  → ( ".." | "record" | "row" | "unsized" )? IDENTIFIER ( ":" BoundList )?
AssocTypeDecl → "unsized"? "type" IDENTIFIER ( ":" BoundList )? ";"
```

`unsized` is a keyword only in these two positions.

**2c. Associated types.** An associated type is sized unless declared `unsized type`. `Deref` declares
`unsized type Target;` (RFC-0242), so `List<T>` dereferences to `[T]` and `String` to `str`, and `&*list` is a
`&[T]`.

**2d. `Self`.** In an aspect, `Self` is an `unsized` parameter, so `str` and `[T]` may implement an
aspect such as `Show`, and `Dyn<A>` implements `A` (RFC-0274 section 8 rule 6). A method whose signature holds `Self` by value (`fun into(self)`,
`fun make() -> Self`) is not callable on an unsized `Self` except where RFC-0274 section 8 rule 5 calls it through an
owning pointer. Whether an unsized type's implementation must still provide such a method is open question 1.

**2e. Implied sizedness.** Nothing is inferred: a parameter used only behind pointers is still sized unless it says
`unsized`. A generic function that should accept `&[T]` and `&str` as `&S` declares `unsized S`.

## 3. Pointers to unsized values

**3a. `CoerceUnsized`.** std declares a marker aspect, a lang item (RFC-0249):

```metel
@lang::coerce_unsized aspect CoerceUnsized { }     // in std::lang

extend<'a, unsized T> Ref<'a, T>: CoerceUnsized;
extend<'a, unsized T> RefVar<'a, T>: CoerceUnsized;
extend<'a, unsized T> RefOwn<'a, T>: CoerceUnsized;    // RFC-0301
extend<unsized T> Box<T>: CoerceUnsized;                // RFC-0289
```

A type implementing it is a pointer to its last `unsized` type parameter: its value is a pointer to that target, with
the target's metadata (section 3b). The compiler relies on that layout, and cannot check it from the declaration, so
**only the standard library may implement `CoerceUnsized`** (`T0045` elsewhere), as with `OwnsTarget` (RFC-0289
section 2a). `Rc`, `Arc`, arena boxes and raw pointers (RFC-0026) get the rules by implementing it, not by their names.
A user type that holds a `Box<T>` field is a struct, not a pointer, and does not convert (open question 2).

**3b. Metadata.** A pointer to a sized value is an address. A pointer to an unsized value is an address and metadata:

| Target | Metadata |
|---|---|
| sized | none |
| `[T]` | the number of elements, a `u64` |
| `str` | the number of bytes, a `u64` |
| `exists<T: B> Body` | the table of RFC-0274 section 8 rule 2: the evidence for each bound, and the hidden type's size, alignment and destructor |

The metadata is not a type a program names, and no operation reads it except those of the target: `len()` on `[T]` and
`str`, the dispatch of a method through `Dyn<A>`. A pointer's metadata never changes while the pointer lives.

## 4. Unsized places

`*p`, for a pointer `p` to an unsized target, is a place (RFC-0242). It may be:

- **borrowed or reborrowed**: `&*p`, `&var *p`, and the auto-borrow of a method call, which pass the metadata on;
- **indexed and sliced**: `(*p)[i]` is a sized element place of a `[T]`; `&(*p)[a..b]` is a `&[T]` with a new length,
  and the same holds for byte ranges of `str` (RFC-0277);
- **opened**, for an existential, as RFC-0274 section 3 says;
- **dropped** by its owner: dropping a `Box<[T]>` drops its `len` elements in order, dropping a `Box<Dyn<A>>` runs the
  destructor in the table, and dropping a `Box<str>` drops nothing before the storage is released (RFC-0289 section 4).

It may not be read, copied or moved as a whole, or assigned as a whole (`*p = v`), since none of these has a size to
use. An element of a `[T]` behind `&var` may be assigned: `(*p)[i] = v`. A size or alignment query on an unsized
type is an error; on a value through a pointer it is open question 4.

Drop checking is unchanged: dropping a `[T]` uses what dropping a `T` uses
(`spec.ownership.borrow-checking.liveness.legality-2` clause 3, applied to the elements), and an existential is a type
whose destruction is not known (clause 6).

## 5. The unsizing conversion

**5a. Unsizing.** A type `S` **unsizes to** `U` when:

- `S` is `[T; N]` and `U` is `[T]`; the metadata is `N`.
- `S` is sized, `U` is `exists<T: B> Body`, and `S` satisfies the existential (RFC-0274 section 8 rule 3); the metadata
  is `S`'s table. `Dyn<Shape>` from `Circle`, and `Dyn<Show>` from `[i64; 3]`.

An unsized `S` does not unsize further: `[T]` does not become `Dyn<A>`, since its table would need a size.

**5b. The conversion.** A value of `P<.., S>` converts to `P<.., U>`, for a type `P` that implements `CoerceUnsized`, when
`S` unsizes to `U` and every other argument of `P` is the same:

```metel
let a: [i64; 3] := [1, 2, 3];
let s: &[i64] := &a;                         // Ref<[i64; 3]> to Ref<[i64]>, length 3
let b: Box<[i64]> := Box::new([1, 2, 3]);    // Box<[i64; 3]> to Box<[i64]>
let d: &Dyn<Shape> := &circle;               // packing, RFC-0274 section 8 rule 3
```

It applies implicitly at the positions where a concrete value becomes an aspect object today
(`spec.declarations.aspects.dyn-aspect.legality-6`): a binding, a `var` reassignment, an argument, a return value, a
`break` value, an ascription, a struct-literal field and an array-literal element. The target is not moved, and the
anchors of `P` are kept, so `&('a) [T; N]` becomes `&('a) [T]`. The reverse is rejected: a `&[T]` is not a `&[T; N]`,
since no length in the type can match a length known only at run time.

**5c. One pointer deep.** Only the target of the outermost pointer changes. `&Box<[i64; 3]>` does not become
`&Box<[i64]>`, and `Option<Box<[i64; 3]>>` does not become `Option<Box<[i64]>>`: the inner pointer would have to gain
metadata in memory that the outer one does not own. A program converts the inner value where it reaches it, after a
`match` or inside a `map` whose closure states the result type.

**5d. No bare `[T; N]` to `[T]`.** `[T]` has no values, so the conversion the spec states today for bare arrays
(`spec.types.arrays`) becomes the case `P = Ref`: `let nums: &[i64] := &[1, 2, 3];`. A function that took `[i64]`
takes `&[i64]`, and a caller passes `&a`.

**5e. Not a conversion of this RFC.** `&String` to `&str` and `&List<T>` to `&[T]` go through `Deref` (section 2c,
RFC-0277 open question 2), not unsizing: the target is a different value, not the same value seen with less type
information. Adding an aspect to an object's bound (RFC-0286) and dropping one are conversions between existentials,
specified there.

## 6. What changes in programs

- **Slices.** `[T]` written as a type becomes `&[T]`, and `&var [T]` is a mutable slice (RFC-0124 open question 1). A
  tool rewrites the corpus: a parameter, local, field or result of type `[T]` becomes `&[T]`, and an argument `a` of type
  `[T; N]` or `List<T>` becomes `&a`. A field of type `[T]` gains an anchor parameter on its struct, as a reference field
  does (RFC-0067).
- **Texts.** `str` follows RFC-0277.
- **Aspect objects.** `dyn A` by value becomes `Box<Dyn<A>>` (RFC-0274 section 8 rule 4, RFC-0289 section 6).
- **Generic code.** Unchanged unless it wants unsized arguments.

---

## Alternatives Considered

**Keep `[T]` as a `Copy` view (RFC-0124 option b).** No spelling change, but `[T]` would be a reference that is not
written as one, with its own borrow rules beside `&T`, `str` would need the same exception, and `Box<[T]>` would have no
target type. Three unsized shapes are already designed as targets of pointers; a fourth model for slices alone is
the local exception this rewrite removes.

**A closed list of pointer kinds** (the first version). `Box`, `RefOwn`, `Rc` and an arena box are all std types, and
each would extend the list. A marker aspect names the property instead, as `OwnsTarget` and `Reborrow` do.

**Rust's `T: ?Sized`.** It removes a bound that is not written, and is the only bound of its kind. The corpus used it
(RFC-0067, RFC-0274, RFC-0301), and those uses read as `unsized T`. A word in the parameter's existing prefix
(`record`, `row`) says what the parameter is, as those do. `T: !Sized` would mean "never sized", which is wrong.

**Unsized by default, with a `Sized` bound.** Every generic body that holds a `T` would need the bound. Sized is the
common case.

**Inferring `unsized` from use.** A parameter used only behind pointers could be taken as unsized. Then a body change,
holding a `T` in a local, would change which callers type-check, and the signature would stop saying it.

**User-defined unsized types now.** A struct with an unsized last field (Rust's custom DSTs) needs metadata for the
struct, layout rules and construction through unsafe code. No RFC needs it yet (open question 3).

---

## Open Questions

1. **By-value `Self` methods of an unsized implementation.** When `str` implements an aspect with `fun into(self)`, must
   it provide the method, which nothing can call, or is the method left out? Rust requires it unless `where Self: Sized`
   is written on the method. Proposed: a method whose signature holds `Self` by value is implemented only for sized
   types, and an unsized implementation omits it.
2. **User pointer types.** A struct whose one pointer field converts (`struct Shared<unsized T> { inner: Rc<T> }`) could
   convert as its field does, as Rust's `CoerceUnsized` allows for such structs. It waits for unsafe code (RFC-0026),
   since a user pointer type over raw storage is the main case.
3. **User-defined unsized types.** A struct with an unsized last field. Not needed by any RFC yet.
4. **The size of a value through a pointer.** A query that reads the metadata (Rust's `size_of_val`) waits for the
   layout rules, which have no RFC.
5. **Exposing metadata.** Rust's unstable `Pointee::Metadata` lets a program split and rebuild a pointer. Not proposed;
   it needs raw pointers.

---

## Interactions

- **RFC-0124.** Answers its open question 2 with option (a). Its open question 7 (composing `[T]` with a pointer type)
  is answered by sections 3 and 5, with `Box` in place of the refused `@a T`; dynamic-size allocation stays with
  RFC-0143.
- **RFC-0067.** `Ref` and `RefVar` declare `unsized T`; the desugaring of `&[T]` and `&str` is unchanged.
- **RFC-0242.** `Deref` and its relatives declare `unsized type Target`. Places through a pointer to an unsized target
  follow section 4. Integration changes the spec's declarations of `Deref` (`spec.ownership.dereference`,
  `spec.attributes.lang-items`) and its description of `[T]` as a `Copy` view (`spec.types.arrays`).
- **RFC-0274.** Its section 8 is the third unsized type, and its packing is section 5a's second case. Its rule 6's
  `S: Shape + ?Sized` is `unsized S: Shape`.
- **RFC-0277.** `str` is the second unsized type; `&str` and `Box<str>` follow sections 3 to 5.
- **RFC-0289.** `Box` declares `unsized T` and implements `CoerceUnsized`; its section 6 conversion is section 5b.
- **RFC-0301.** `RefOwn` declares `unsized T` and implements `CoerceUnsized`.
- **RFC-0122.** Drop checking for unsized targets is section 4's last paragraph; no rule changes.
- **RFC-0249.** `coerce_unsized` is a new lang key.

---

## References

- RFC-0124 (Sequence types), `1-under-review`: open questions 1, 2 and 7.
- RFC-0067 (Lifetime anchors), `3-integrated`: `Ref<'a, T>` and the desugaring of `&[T]`.
- RFC-0274 (Existential types), `1-under-review`, section 8.
- RFC-0277 (Strings and string literals), `1-under-review`.
- RFC-0289 (Owning pointer `Box`), `1-under-review`, sections 2a and 6.
- RFC-0053 (Fixed-size arrays), `4-implemented`: the bare `[T; N]` to `[T]` conversion that section 5d replaces.
- RFC-0126 (`T[]` as a `Copy` borrowed view), `4-implemented`: the interim model that section 6 ends.
- RFC-0171 (Prefix array syntax `[T]` and `[T; N]`), `4-implemented`: the spelling is kept; `[T]` names the unsized type.
- Rust: `Sized`, `?Sized`, `CoerceUnsized` and `Unsize`; the Rust Reference, "Dynamically Sized Types".

---

## Decision

**Outcome:** *(pending)*
**Target:** v0.18.0, Storage contract.
