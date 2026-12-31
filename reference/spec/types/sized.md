---
sidebar_position: 12
---

# Sized and unsized types

> **Pending** metel-core#2594 the compiler does not yet have the `Sized` aspect, the `~` bound, `CoerceUnsized` or unsized `[T]`; `[T]` is still the `Copy` view of [Arrays](arrays.md).

A type is **sized** when its size is known from the type. [`[T]`, a run of `T`s whose length a value carries, is
**unsized**](#spec.types.sized.unsized-types.legality-1): it is used behind a pointer, `&[T]` or `&var [T]`, and the
pointer carries the length. Every other type is sized when its parts are.

## Unsized types

`[T]` is shorthand for the standard type `Slice<T>`, a [lang item](../attributes/lang-items.md). [No struct, enum,
tuple, record or array holds an unsized type by value](#spec.types.sized.unsized-types.legality-2), and [an unsized
type is written only where no value of it is held](#spec.types.sized.unsized-types.legality-3): as the target of a
pointer, as the argument of a parameter that allows it, in a type alias, as the type of a place reached through a
pointer, and as the target of an `extend` or the subject of a bound.

<!-- doc-example: skip reason="pending: metel-core#2594 unsized [T] is not yet implemented" -->
```metel
struct Packet<'a> { id: u64, body: &('a) [u8] }    // allowed: behind a reference

fun first(xs: &[i64]) -> i64 { (*xs)[0] }

fun main() {
    let a := [1, 2, 3];
    let s: &[i64] := &a;                            // &[i64; 3] converts to &[i64]
    assert(first(s) == 1);
    assert(s.len() == 3);
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.sized.unsized-types.legality-1}

`[T]`, for a sized `T`, is unsized: a run of `T`s whose length is not part of the type. `[T]` and `Slice<T>` are one
type, and an implementation for either is an implementation for both. `Slice<T>` has no anchor parameter of its own and
keeps every anchor of `T`. [`str`](text.md#spec.types.text.the-text-types.legality-1) and
[`text_os`](text.md#spec.types.text.platform-text.legality-1), runs of bytes
whose length is not part of the type, are unsized. Every other type is sized when its parts are: a primitive, a reference, a struct, enum,
tuple or record whose fields are sized, `[T; N]` for a sized `T`, and a type parameter whose effective bounds prove it
sized ([rule](#spec.types.sized.the-sized-aspect.legality-3)).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="Unsized [T] is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0172](../../../rfcs/3-integrated/rfc-0172-sized-and-unsized-kinds-and-a-generalized-unsizing-coercion.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: Unsized [T] is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.sized.unsized-types.legality-2}

A struct, enum, tuple, record or array type that holds an unsized type by value is an error at its declaration:
`struct Packet { id: u64, body: [u8] }` is rejected at `body`. Holding one behind a pointer is allowed.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="Unsized [T] is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: Unsized [T] is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.sized.unsized-types.legality-3}

An unsized type, or a type parameter whose effective bounds do not prove it sized, may be written as the target of a
pointer type, as the argument of a type parameter bounded `~Sized` and as an associated type bounded `~Sized`, in a
type alias, which is checked after its expansion, as the type of a place reached through a pointer, and as the target
of an `extend` or the subject of a bound. It is an error as the type of a local, a parameter, a result, a field, an
element, a capture by value or a value expression, with one exception: the
[unsized initializer](../declarations/aspects/dyn-aspect.md#spec.declarations.aspects.dyn-aspect.legality-9) of a
method returning `Self` called through an object, which is written only as the argument of a placing constructor.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="Unsized [T] is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: Unsized [T] is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## The `Sized` aspect

`Sized` is a **default aspect**: std declares it, the compiler implements it for every sized type, and [every type
parameter and associated type has it as an implied bound](#spec.types.sized.the-sized-aspect.legality-2). [A bound
`~Sized` suppresses it](#spec.types.sized.the-sized-aspect.legality-2), so a parameter may also be instantiated with an
unsized type. `~` applies only to a default aspect, and `Sized` is the only one. A type parameter is sized unless it
says otherwise, so every parameter written without `~Sized` keeps its meaning.

<!-- doc-example: skip reason="pending: metel-core#2594 the ~ bound is not yet implemented" -->
```metel
aspect Count { fun count(&self) -> i64; }

extend [i64]: Count {
    fun count(&self) -> i64 { self.len() }
}

fun count_of<S: Count + ~Sized>(s: &S) -> i64 { s.count() }

fun main() {
    let a := [1, 2, 3];
    let s: &[i64] := &a;
    assert(count_of(s) == 3);               // S is [i64]
}
```

[In a body, a value of a parameter's type may be held, passed, returned or moved only when its bounds prove it
sized](#spec.types.sized.the-sized-aspect.legality-3): the implied bound, or an aspect among its bounds that requires
`Sized`. `~Sized` [differs from `!Sized`](#spec.types.sized.the-sized-aspect.legality-4): `~Sized` removes the implied
bound, so the parameter may be sized or not, while the [negative bound](../declarations/aspects/negative-bounds.md)
`!Sized` requires it not to be sized. [An aspect's `Self` starts without
`Sized`](#spec.types.sized.the-sized-aspect.legality-6), so `[T]` may implement an aspect; [a method that holds `Self`
by value is sized-only](#spec.types.sized.the-sized-aspect.legality-6), and an implementation for an unsized type omits
it.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.sized.the-sized-aspect.legality-1}

`Sized` is the aspect with the lang key `sized`, `@lang::sized aspect Sized { }`, declared by the standard library. It
is a default aspect, which only the standard library declares; no program declares one. The compiler implements it
for every sized type and for no unsized type. An implementation of `Sized` written in a program, positive (`extend S: Sized;`) or
negative (`extend S: !Sized;`), is [`T0045`](../../error-codes.md#t0045--misused-std-only-attribute-or-aspect-property).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="The Sized aspect is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: The Sized aspect is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.sized.the-sized-aspect.legality-2}

Every type parameter and every associated type has the implied bound `Sized`. A bound `~A` suppresses the implied bound
of a default aspect `A` and keeps every aspect that `A` requires, and is written where the binder's bounds are: for a type parameter, its parameter list or a
`where` clause of its declaration, whose opt-outs are collected from both before any bound is checked; for an
associated type, the bound list of its declaration, `type Target: ~Sized;`. `~A` for an aspect that is not a default
aspect is an error, and so are `T: Sized + ~Sized`, wherever the two are written, and an opt-out on a row or record
binder, which has no default aspects, including the field-wise form `where ..T: ~Sized`. Writing `T: Sized` is allowed and changes nothing.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="The ~ bound is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0172](../../../rfcs/3-integrated/rfc-0172-sized-and-unsized-kinds-and-a-generalized-unsizing-coercion.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: The ~ bound is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.sized.the-sized-aspect.legality-3}

A value of a type parameter's type may be held by value, as a local, a parameter, a result, a field, an element or a
capture, only when the parameter's effective bounds prove it sized: the implied bound, or an aspect among its bounds
that requires `Sized`. `fun f<T: ~Sized>(x: T)` is an error at `x`; `fun id<T: A + ~Sized>(x: T) -> T` is not when
`A` requires `Sized`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="The Sized aspect is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: The Sized aspect is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.sized.the-sized-aspect.legality-4}

`T: !Sized` is decided by the compiler's own `Sized`, as `T: Sized` is. It leaves the implied `Sized` in force, so on
its own it cannot be satisfied; a body that accepts only unsized types writes `T: ~Sized + !Sized`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="The Sized aspect is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: The Sized aspect is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.sized.the-sized-aspect.legality-5}

Whether a parameter is `~Sized` is declared, never inferred from its uses. Its kind is checked at every application: an
explicit or inferred argument, an associated-type binding and a type alias after its expansion. In an associated-type
binding, `A<Item = U>`, `U` satisfies both the associated type's declared bounds and its own: `A<Item = [i64]>` is an
error when `A` declares `type Item;`. An expected type does not instantiate a sized parameter with an unsized type:
the argument's own type is inferred, and the result then converts ([Unsizing](#unsizing)).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="The Sized aspect is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: The Sized aspect is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.sized.the-sized-aspect.legality-6}

In an aspect, `Self` has no implied `Sized`; an aspect that needs a sized `Self` requires it, `aspect A requires
Sized`. A method whose signature holds `Self` by value, `fun into(self)` or `fun make() -> Self`, is sized-only: it is
declared and checked as if `Self` were sized, a default body may hold `Self` by value, and it is not callable on an
unsized `Self`. An implementation for an unsized type omits every sized-only method. An unsized type is never `Copy`,
and a `Deinit` implementation for an unsized type is an error.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="The Sized aspect is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: The Sized aspect is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.sized.the-sized-aspect.legality-7}

Whether a type parameter's bounds prove it sized is decided from its effective bounds: its written bounds and the
implied `Sized` after its opt-outs, together with every aspect they require, transitively. This is the bound set a
generic body is checked against for `Sized`, in place of membership in the environment alone
([rigid type parameters](generics/rigid-type-parameters.md)).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="The Sized aspect is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: The Sized aspect is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Pointers to unsized values

A pointer to a sized value is an address. [A pointer to an unsized value is an address and
metadata](#spec.types.sized.pointers-to-unsized-values.legality-2): for `[T]`, the number of elements. A program never
names the metadata; `len()` reads it. [The pointer types that may point to an unsized value implement the marker
aspect `CoerceUnsized`](#spec.types.sized.pointers-to-unsized-values.legality-1), which only the standard library
implements: `Ref` and `RefVar`, the types of `&T` and `&var T`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.sized.pointers-to-unsized-values.legality-1}

`CoerceUnsized` is the marker aspect with the lang key `coerce_unsized`, declared by the standard library. A type
implementing it has exactly one type parameter bounded `~Sized`, its target, wherever it stands among the parameters,
and its value holds a pointer to the target with the target's metadata. Its conversion (section Unsizing) keeps the
address, the provenance and every other argument of the type. `Ref<'a, T: ~Sized>`, `RefVar<'a, T: ~Sized>` and [`Box<T: ~Sized>`](box.md#spec.types.box.unsized-targets.legality-1) implement it. An implementation outside the standard library
is [`T0045`](../../error-codes.md#t0045--misused-std-only-attribute-or-aspect-property).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="CoerceUnsized is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0172](../../../rfcs/3-integrated/rfc-0172-sized-and-unsized-kinds-and-a-generalized-unsizing-coercion.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: CoerceUnsized is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.sized.pointers-to-unsized-values.legality-2}

A pointer to a `[T]` carries the number of elements, a `u64`, as its metadata, and a pointer to a `str` or a `text_os`
the number of bytes, a `u64`; a pointer to a sized value carries none.
The metadata is not a type a program names, no operation reads it except those of the target, and it never changes
while the pointer lives.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="Unsized [T] is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: Unsized [T] is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Unsized places

`*p`, for a pointer `p` to a `[T]`, is a place. [It may be borrowed, reborrowed, indexed and
sliced](#spec.types.sized.unsized-places.legality-1): `&(*p)[a..b]` is a `&[T]` with a new length. [It may not be read,
copied, moved or assigned as a whole](#spec.types.sized.unsized-places.legality-2), since none of these has a size to
use. An element behind `&var` may be assigned when its type is [`Discard`](../ownership/classes.md); nothing is moved
out of an element.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.sized.unsized-places.legality-1}

For a pointer `p` to an unsized target, `*p` is a place of the target's type. A size or alignment query on an unsized
type is an error. For a pointer to a `[T]`, the place may be borrowed and reborrowed, `&*p` and `&var *p`,
and auto-borrowed by a method call, each passing the metadata on. `(*p)[i]` is a place of type `T`; `(*p)[a..b]`, for a
half-open range of `u64` ([index rule](arrays.md#spec.types.arrays.legality-3)), is a place of type `[T]`, borrowed as `&(*p)[a..b]` with the length `b - a`. A borrow of a range borrows
the whole indexed place, as an index does
([places and loans](../ownership/borrow-checking.md#spec.ownership.borrow-checking.places-and-loans.legality-2)).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="Unsized [T] is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: Unsized [T] is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.sized.unsized-places.legality-2}

An unsized place is not read, copied, moved or assigned as a whole: `let x := *p` and `*p = v` are errors. An element
of a `[T]` behind `&var` may be assigned, `(*p)[i] = v`, only when `T: Discard`; the new value is written first and the
old one is dropped after, so the element is initialized throughout, and a panic in that drop leaves the new element in
place. Nothing is moved out of an element, or out of a place under one, through any pointer. A `Copy` element may be
read. Drop checking a `[T]` uses what dropping a `T` uses.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="Unsized [T] is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0172](../../../rfcs/3-integrated/rfc-0172-sized-and-unsized-kinds-and-a-generalized-unsizing-coercion.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: Unsized [T] is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Unsizing

[A type `S` unsizes to an unsized type `U`](#spec.types.sized.unsizing.legality-3) when a pointer to an `S` can be
viewed as a pointer to a `U` by adding metadata; one case is `[T; N]`, which unsizes to `[T]` with the metadata
`N`, and a value unsizes to an [existential](existentials.md) that hides its type, with a table as metadata.

[A value of `P<.., S>` converts to `P<.., U>`](#spec.types.sized.unsizing.legality-1) for a pointer type `P` that
implements `CoerceUnsized` and an `S` that unsizes to `U`, at the positions where a concrete value
becomes an [aspect object](../declarations/aspects/dyn-aspect.md): `let s: &[i64] := &a;`. The target does not move,
and the anchors are kept. [Only the outermost pointer converts](#spec.types.sized.unsizing.legality-2): `&&[i64; 3]`
does not become `&&[i64]`, and a callable's parameters or result never convert.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.sized.unsizing.legality-1}

A value of `P<.., S>` converts to `P<.., U>`, for a type `P` that implements `CoerceUnsized`, when `S`
[unsizes to](#spec.types.sized.unsizing.legality-3) `U` and every other argument of `P` is the same. The conversion applies implicitly at a binding, a `var`
reassignment, an argument, a return value, a `break` value, an ascription, a struct-literal field and an
array-literal element, the positions and limits of the
[aspect-object coercion](../declarations/aspects/dyn-aspect.md#spec.declarations.aspects.dyn-aspect.legality-6), so a
heterogeneous array literal converts its elements only where it is bound with a declared element type. The pointer's metadata becomes
the metadata of the unsizing, its address, provenance and anchors are kept, and the target is not moved. An exclusive reference converts as a reborrow: the
converted `&var [T]` holds the exclusive loan of the original place while it is live. A `&[T]` does not convert to a
`&[T; N]`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="The unsizing conversion is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0172](../../../rfcs/3-integrated/rfc-0172-sized-and-unsized-kinds-and-a-generalized-unsizing-coercion.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: The unsizing conversion is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.sized.unsizing.legality-2}

Only the target of the outermost pointer converts: `&&[i64; 3]` does not convert to `&&[i64]`, nor
`Option<&[i64; 3]>` to `Option<&[i64]>`. Unsizing never applies to the parameters or result of a callable: a
`fun(&[i64])` does not convert to a `fun(&[i64; 3])`. Unsizing changes the type, not what the value owes: a `[T]` is
linear when `T` is, and a borrow that converts leaves the obligation with the lender.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="The unsizing conversion is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: The unsizing conversion is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.sized.unsizing.legality-3}

A type `S` unsizes to a type `U` exactly in these cases, each with the metadata a pointer to `U` then carries:

1. `[T; N]` unsizes to `[T]`, for every `T` and `N`, with the metadata `N`.
2. `S` unsizes to an unsized [existential](existentials.md#spec.types.existentials.sized-and-unsized-existentials.legality-1)
   `exists<T: B> Body` when `S` is exactly `Body` with a sized witness `C` for `T`, `C` satisfies `B`, and the
   [escape judgment](existentials.md#spec.types.existentials.packing.legality-3) holds, with the metadata a table of
   the evidence for `B` from `C` and the size, alignment and destructor of `S`. So `Circle` unsizes to `Dyn<Shape>`.
   A sized existential is not a target: it is packed as a value.

No other pair unsizes: an unsized `S` does not unsize further, and the relation is not reflexive or transitive. The
relation is used by the [unsizing conversion](#spec.types.sized.unsizing.legality-1), and by index and method lookup
on a `[T; N]` ([Indexing](arrays.md#spec.types.indexing.legality-2)), which take the `[T]` it unsizes to.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="The unsizing conversion is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: The unsizing conversion is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>
