---
sidebar_position: 2
---

# Lang Items

The compiler relies on some items of the standard library: `Copy` decides whether a use copies,
`Option`'s variants are what `?` and `for` match, the primitive types are the types of literals. It
finds each such item by a *key*, an attribute that the standard library writes on it, never by its
name or module.

> **Pending** metel-core#2553 the current interpreter finds these items by name.

<!-- doc-example: skip reason="pending: metel-core#2553 lang keys are not yet implemented" -->
```metel
@lang::copy
pub declared derivable aspect Copy requires derived Clone, !Deinit { }
```

## Keys

[Each key is a std-only attribute declared in `std::lang`](#spec.attributes.lang-items.legality-1), whose receiver is the
kind of item the key accepts. `@lang::copy` resolves as any attribute does, so a misspelled key is
`T0003`, a key on the wrong kind of item is `T0059`, and a key used outside the standard library is
`T0045`. `std::lang` is the compiler's table: it declares the keys, the
[compiler attributes](compiler-attributes.md) and the [kinds of item](index.md#kinds-of-item), and the
compiler reaches the standard library only through it. A keyed item is declared wherever the standard
library puts it (`Copy` and `i64` in `std::core`); `std::lang` declares the attribute `i64`, the key,
not the type.

[The key set is closed](#spec.attributes.lang-items.legality-2): it is the table below. [Each key is carried by exactly one
item, and an item carries at most one key](#spec.attributes.lang-items.legality-3). [A keyed item must match the key's
reference declaration](#spec.attributes.lang-items.legality-4), so a wrong item never reaches a rule that assumes its shape.
These are checked when the standard library is loaded, whether or not a program uses the key.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.attributes.lang-items.legality-1}

Each lang key is a `pub` attribute declared in `std::lang`, without a body, marked `@std_only`, whose only parameter is its receiver, of the kind of item the key's reference declaration declares.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="Lang keys are not yet implemented in the current interpreter." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0249](../../../rfcs/3-integrated/rfc-0249-lang-items-replace-aspect-declaration-properties.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: Lang keys are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.lang-items.legality-2}

The lang keys declared in `std::lang` are exactly those of the key table. A key the table does not list, or a listed key that `std::lang` does not declare, is an error when the standard library is loaded.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="Lang keys are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: Lang keys are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.lang-items.legality-3}

Each lang key is carried by exactly one item of the standard library, and no item carries two keys. A violation is an error when the standard library is loaded.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="Lang keys are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: Lang keys are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.lang-items.legality-4}

An item carrying a lang key matches the key's reference declaration in every component of its elaborated declaration: properties, class keywords, type parameters up to renaming and their bounds, super-aspects, methods with their signatures and names, associated types, variants and fields. The item's own name, the names of its own fields and its visibility are not compared. A mismatch is an error at the item when the standard library is loaded.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="Lang keys are not yet implemented in the current interpreter." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0249](../../../rfcs/3-integrated/rfc-0249-lang-items-replace-aspect-declaration-properties.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: Lang keys are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.lang-items.legality-5}

A `some` key and a `none` key are carried by the variants of one enum that has no other variant, and so are an `ok` key and an `err` key.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="Lang keys are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: Lang keys are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.lang-items.legality-6}

Every rule of this specification that depends on an item of the standard library finds the item through its lang key. The exceptions are the compiler attributes, `std::lang`'s receiver groups such as `MustUseTarget`, and the kinds of item with their groups: these are found by their names in `std::lang` ([the attribute table](compiler-attributes.md#spec.attributes.the-attribute-table.legality-7)). No rule depends on any other name or module path.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="Testable with a standard library that renames the variant keyed some and its field and then exercises ? and for; lang keys are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0249](../../../rfcs/3-integrated/rfc-0249-lang-items-replace-aspect-declaration-properties.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: Testable with a standard library that renames the variant keyed some and its field and then exercises ? and for; lang keys are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## The Key Table

> **Pending** metel-core#848 the standard library does not yet declare `Ref` and `RefVar`.

> **Pending** metel-core#2571 the standard library does not yet declare `Deref`, `DerefVar`, `Reborrow` and `CoerceShared`.

Each key names the smallest declaration a rule relies on, so `?` and `for` rely on two variants of
`Option` and of `Result`, not on the enums' other declarations. A reference declaration gives the shape
the compiler relies on; `_T`-style names are type parameters, `_` is a name not compared, and `..`
marks what a key leaves free: the other variants of a variant key, the fields of a struct key. For `ref` and
`ref_var` the compiler relies on the two parameters, an anchor and a type, and on `Ref` being `Copy`; their
representation is the compiler's.

```text
@lang::copy     declared derivable aspect Copy requires derived Clone, !Deinit { }
@lang::discard  aspect Discard { }
@lang::clone    derivable aspect Clone { fun clone(&self) -> Self; }
@lang::deinit   aspect Deinit { fun deinit(self); }
@lang::eq       aspect Eq { fun eq(&self, other: &Self) -> boolean; }
@lang::display  aspect Display { fun to_string(&self) -> String; }
@lang::iterable aspect Iterable<_T> { fun next(&var self) -> Option<_T>; }
@lang::from     aspect From<_S> { fun from(value: _S) -> Self; }
@lang::call_once aspect CallOnce<.._Args, _Ret> { fun call_once(self, args: .{ _Args }) -> _Ret; }
@lang::call_mut aspect CallMut<.._Args, _Ret> requires CallOnce<_Args, _Ret> { fun call_mut(&var self, args: .{ _Args }) -> _Ret; }
@lang::call     aspect Call<.._Args, _Ret> requires CallMut<_Args, _Ret> { fun call(&self, args: .{ _Args }) -> _Ret; }
@lang::i64 @native copy type i64;            // and boolean, char, i8 .. u64, f32, f64
@lang::string @native type String;
@lang::str      struct Str { .. }                           // the unsized str, valid UTF-8
@lang::text_os  struct TextOs { .. }                        // the unsized text_os, platform text
@lang::from_string_literal aspect FromStringLiteral requires Sized { fun from_literal(text: &str) -> Self; }
enum _<_T> { @lang::some _ { pub _: _T }, @lang::none _, .. }
enum _<_T, _E> { @lang::ok _ { pub _: _T }, @lang::err _ { pub _: _E }, .. }
@lang::range    struct Range<_T> { _start: _T, _end: _T }   // and range_inclusive
@lang::ref      copy struct Ref<'_a, _T: ~Sized> { .. }             // Copy for every _T, with no bound on _T
@lang::ref_var  struct RefVar<'_a, _T: ~Sized> { .. }
@lang::deref    aspect Deref { type Target: ~Sized; fun deref(&self) -> &Self::Target; }
@lang::deref_var aspect DerefVar requires Deref { fun deref_var(&var self) -> &var Self::Target; }
@lang::reborrow aspect Reborrow { }
@lang::sized    aspect Sized { }                            // a default aspect: implied, suppressed with ~Sized
@lang::slice    struct Slice<_T> { .. }                     // the unsized [T]
@lang::array    struct Array<_T, comptime _N: u64> derives Clone(_T), Copy(_T) { .. }   // [T; N], N elements inline
@lang::slice_index aspect SliceIndex<_S: ~Sized> { type Output: ~Sized; fun get(self, s: &_S) -> Option<&(s) Self::Output>; fun get_var(self, s: &var _S) -> Option<&var(s) Self::Output>; }
@lang::coerce_unsized aspect CoerceUnsized { }
@lang::box      struct Box<_T: ~Sized> { .. }               // the owning heap pointer
@lang::owns_target aspect OwnsTarget requires DerefVar { }   // the target is a place of the value
@lang::coerce_shared aspect CoerceShared<_S> { }
```

> **Pending** metel-core#2598 the standard library does not yet declare the keys `str`, `text_os` and `from_string_literal`; they are required once the text types ship.

> **Pending** metel-core#2606 the standard library does not yet declare the key `slice_index`.

> **Pending** metel-core#2608 the standard library does not yet declare the key `array`, whose declaration has a
> length binder ([Length parameters](../types/arrays.md#spec.types.length-parameters.legality-7)); a keyed declaration's
> length binders are compared with its expected shape by position and type.

| Key | Item | What the compiler relies on |
|---|---|---|
| `copy` | `Copy` | By-value use duplicates; the `copy` class keyword ([Copy](../ownership/copy.md)) |
| `discard` | `Discard` | The `Discard` capability and its entailment from `Copy` ([ownership classes](../ownership/classes.md)) |
| `clone` | `Clone` | The provided `Clone` of `Copy` types; derivation ([Clone](../ownership/clone.md)) |
| `eq` | `Eq` | `==` and `!=` on a type parameter bounded by `Eq` |
| `deinit` | `Deinit` | Runs when a value ends; excluded from `Copy` ([drop](../ownership/drop.md)) |
| `display` | `Display` | The bound of `print` and `println`; string interpolation |
| `iterable` | `Iterable` | `for` loops |
| `from` | `From` | `as` conversions |
| `call_once`, `call_mut`, `call` | `CallOnce`, `CallMut`, `Call` | Function types and calling a value ([callable types](../functions/callable-types.md)) |
| `boolean`, `char`, `i8` .. `u64`, `f32`, `f64`, `string` | the primitive types and `String` | Literals and their types ([primitives](../types/primitives.md)) |
| `str`, `text_os` | `str`, `text_os` | The unsized text types and their byte-length metadata ([`str`](../types/text.md#spec.types.text.the-text-types.legality-1), [`text_os`](../types/text.md#spec.types.text.platform-text.legality-1)) |
| `from_string_literal` | `FromStringLiteral` | The types a string literal may take ([Text](../types/text.md#spec.types.text.string-literals.legality-1)) |
| `some`, `none` | `Option`'s variants | `for` loops; `?` on options; absent values |
| `ok`, `err` | `Result`'s variants | `?` on results |
| `range`, `range_inclusive` | `Range`, `RangeInclusive` | Range syntax |
| `ref`, `ref_var` | `Ref`, `RefVar` | `&T` and `&var T`, borrows and the borrow rules ([Anchors](../types/anchors.md#spec.types.anchors.reference-types.legality-1)) |
| `deref`, `deref_var` | `Deref`, `DerefVar` | Auto-dereference of library types ([Dereference](../ownership/dereference.md#spec.ownership.dereference.deref-and-derefvar.legality-1)) |
| `sized` | `Sized` | The default aspect of sized types, implied for type parameters and associated types ([Sized and unsized types](../types/sized.md)) |
| `slice` | `Slice<T>` | The unsized type `[T]` ([Sized and unsized types](../types/sized.md)) |
| `array` | `Array<T, N>` | The fixed-size array `[T; N]` ([Length parameters](../types/arrays.md#spec.types.length-parameters.legality-7)) |
| `slice_index` | `SliceIndex<S>` | `[]` and `get` on sequences and text ([Indexing](../types/arrays.md#spec.types.indexing.legality-1)) |
| `coerce_unsized` | `CoerceUnsized` | The pointer types that convert to an unsized target ([Sized and unsized types](../types/sized.md#spec.types.sized.pointers-to-unsized-values.legality-1)) |
| `box` | `Box<T>` | The owning heap pointer, its class, drop and representation ([Box](../types/box.md#spec.types.box.the-type.legality-1)) |
| `owns_target` | `OwnsTarget` | A value's target as a place of the value ([Box](../types/box.md#spec.types.box.places-through-a-box.legality-1)) |
| `reborrow`, `coerce_shared` | `Reborrow`, `CoerceShared` | Reborrowing and sharing library references ([Dereference](../ownership/dereference.md#spec.ownership.dereference.acting-like-a-reference.legality-1)) |

A scalar key also fixes its type's host representation kind ([opaque host
types](../functions/native-functions.md#opaque-host-types)): `boolean` is `bool`, `char` is `char`,
`iN` and `uN` are signed and unsigned `N`-bit integers, `f32` and `f64` are IEEE 754 binary32 and
binary64.

The standard library keeps the guarantees this specification states about its types beyond what the
keys pin: `Option` and `Result` derive `Clone` and `Copy` with their parameters
([declaration clauses](../declarations/aspects/declaration-clauses.md)). Other standard-library items
the specification names, such as `List` and its methods, `print`, `println`, `assert` and `panic`, are
ordinary declarations found by name lookup; no rule depends on them except through a key.
