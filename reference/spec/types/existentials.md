---
sidebar_position: 12.5
---

# Existential types

> **Pending** metel-core#2554 existential types, packing, the type-binder pattern and `Dyn<A>` are not yet implemented.

An **existential type** `exists<T: B> Body` is a value of `Body` for some type `T` that satisfies `B`, where the code
that holds it does not know which. It is the mechanism under [aspect objects](../declarations/aspects/dyn-aspect.md),
`Dyn<A>`, and under written function types; a program that only uses objects needs the everyday chapter and not this
one. This chapter is for writers of libraries that hide a type or a [brand](anchors.md#opened-anchors): typed handles,
arenas, state machines.

<!-- doc-example: skip reason="pending: metel-core#2554 existential types are not yet implemented" -->
```metel
aspect Step { fun step(&var self) -> boolean; }

fun machine() -> exists<T: Step> .{ .state: Box<T>, .steps: i64 } {
    .{ .state = Box::new(Counter(n = 0)), .steps = 0 }   // packed at the return: the witness is Counter
}

fun main() {
    let <S> m := machine();          // opens it: `S: Step` is known here, and nothing else about S
    var state := m.state;
    while (state.step()) { }
}
```

## Syntax

[Three forms are written](#spec.types.existentials.syntax.legality-1): the type `exists<..> Body`, the written pack
`pack<..> e`, and the type-binder pattern `<T> p` that opens an existential.

```text
ExistsType        → "exists" "<" HiddenParam ( "," HiddenParam )* ","? ">" Type
HiddenParam       → IDENTIFIER ( ":" BoundList )?
                  | "'" IDENTIFIER
PackExpression    → "pack" "<" Type ( "," Type )* ","? ">" UnaryExpression
TypeBinderPattern → "<" BinderName ( "," BinderName )* ","? ">" Pattern
BinderName        → IDENTIFIER | "'" IDENTIFIER
```

`ExistsType` is an alternative of `Type`, and its body reaches as far as a type does: `exists<T: A> &T` hides `T` behind
the reference, and `&exists<T: A> T` is a reference to an existential. `PackExpression` is an alternative of
`UnaryExpression`, so `pack<Red> 7 : exists<T: Tag> i64` ascribes the pack. `TypeBinderPattern` is an alternative of
`Pattern`, written wherever a pattern is, including the binding of a `for`. A type parameter's bounds are a
`BoundList` as for a generic parameter, outlives bounds and `~Sized` included; a brand, `'b`, takes no bounds here.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.existentials.syntax.legality-1}

The productions above extend [the grammar](../grammar.md). `exists` and `pack` are contextual keywords: `exists` is a
keyword only at the start of a type and followed by `<`, and `pack` only at the start of a unary expression and
followed by `<`. Elsewhere each is an identifier. A type binder names each hidden parameter of the existential it
opens, in order, with an anchor name for a brand and a type name for a type; a binder with the wrong number or kind of
names is an error.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="The parser does not yet accept existential types, packs or type-binder patterns." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: The parser does not yet accept existential types, packs or type-binder patterns._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## The type

[`exists<T: B> Body` binds a hidden parameter `T` in `Body`](#spec.types.existentials.the-type.legality-1), with
ordinary bounds. [In this version a hidden parameter has at most one aspect
bound](#spec.types.existentials.the-type.legality-2): a combination is named as an aspect,
`aspect AuditedRun requires Run + Audited {}`. [A hidden parameter can be a
brand](#spec.types.existentials.the-type.legality-3), `exists<'b> Arena<'b>`, an identity with no values.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.existentials.the-type.legality-1}

`exists<T: B> Body` binds the type parameter `T` in `Body`, which is any type and may mention `T` any number of times.
The bounds `B` are ordinary bounds: aspects, which give their super-aspects too, outlives bounds, and the `~Sized`
binder ([rule](#spec.types.existentials.sized-and-unsized-existentials.legality-3)). A negative bound on a hidden
parameter is an error. A hidden parameter is a type or a brand; a row, a label or an aspect is not hidden. Two
existential types are the same type when they are equal up to the names of their hidden parameters: the order of the
bounds does not matter, a bound named twice adds nothing, and the arguments of each bound are compared as types are.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Existential types are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0274](../../../rfcs/3-integrated/rfc-0274-existential-types.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Existential types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.the-type.legality-2}

A hidden parameter has at most one aspect bound, its **principal**. Outlives bounds and `~Sized` are not aspect bounds,
and neither is a written `Sized`, which restates the implied bound and [changes nothing](sized.md#spec.types.sized.the-sized-aspect.legality-2):
`exists<T: Shape + Sized> T` is `exists<T: Shape> T`.
`exists<T: Run + Audited> T` is an error, and the diagnostic suggests an aspect that requires both: a principal's
super-aspects are among the facts it gives, so such an existential satisfies a bound on each. Every conversion produces
a type this rule admits.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Existential types are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Existential types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.the-type.legality-3}

`exists<'b> Body` hides a brand: an [anchor](anchors.md) that has no values, no size and no evidence. Opening it gives
an [opened anchor](anchors.md#spec.types.anchors.opened-anchors.legality-1). Code generic over a brand is compiled once.
A pack hides a brand only by [the hiding rule](anchors.md#spec.types.anchors.opened-anchors.legality-4).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Brand existentials are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Brand existentials are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Packing

[Packing chooses the hidden type, checks every bound for it and stores the
evidence](#spec.types.existentials.packing.legality-1), the implementations selected at the pack; an opening uses
them and selects nothing again. [Packing is a conversion](#spec.types.existentials.packing.legality-2): a value
converts to an existential where one is expected, when its type gives the witness, as the result of `machine` above
does and as `let s: &Dyn<Shape> := &circle;` does by unsizing. [A pack is written, `pack<C> e`, only when the value
does not give the witness](#spec.types.existentials.packing.legality-4), as for `exists<T: Tag> i64`. [Every pack
passes one escape judgment](#spec.types.existentials.packing.legality-3): what the hidden type borrows stays visible.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.existentials.packing.legality-1}

A pack of a value of type `S` as `exists<T: B> Body` chooses a witness `C` such that `S` is `Body` with `C` for `T`,
checks that `C` satisfies `B`, and stores the implementations selected for `B` at that place as the existential's
evidence. The witness may itself be an existential or a type parameter of the function that packs. Every anchor that
`C` mentions and the existential's type does not is hidden by the pack, whatever the existential's spelling: `exists`,
`Dyn<A>` or a written function type.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Packing is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0274](../../../rfcs/3-integrated/rfc-0274-existential-types.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Packing is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.packing.legality-2}

A value of type `S` converts to a sized existential `exists<T: B> Body` where the existential is expected, at the
positions of the [unsizing conversion](sized.md#spec.types.sized.unsizing.legality-1), when matching `S` against
`Body` gives one witness for each hidden parameter. A value converts to an unsized existential behind a pointer by
[unsizing](sized.md#spec.types.sized.unsizing.legality-3), under the same condition. Either conversion is a pack, and
never guesses a witness: a hidden parameter that `Body` mentions only through a projection, or not at all, is not
given by `S`, and the conversion is then an error that asks for the [written
form](#spec.types.existentials.packing.legality-4). Where two values with different witnesses meet, as the branches
of an `if`, each converts to the expected type on its own.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Packing is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Packing is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.packing.legality-3}

Every pack, implicit or written, checks the elaborated hidden type, including the captures of a closure and the
evidence it selects:

1. Every loan the hidden type holds is held by the existential's own anchors or outlives bounds. So
   `fun store<T: Display>(x: T) -> Box<Dyn<Display>>` is an error unless a bound on `T` states that it holds no loan.
2. An opened anchor that the hidden type mentions and the existential's type does not is hidden, and
   [the hiding rule](anchors.md#spec.types.anchors.opened-anchors.legality-4) must allow it.
3. An outlives bound is checked against origins that hold both loans and opened anchors
   ([rule](anchors.md#spec.types.anchors.what-an-anchor-means.legality-1)).

Packing never makes a loan longer, and no conversion removes an outlives bound.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="The escape judgment is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: The escape judgment is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.packing.legality-4}

`pack<C1, .., Cn> e` packs `e` with the witnesses `C1` to `Cn`, one for each hidden parameter in order, as the
existential type expected at its position, which an ascription gives where nothing else does:
`pack<Red> 7 : exists<T: Tag> i64`. It is written only where [the conversion](#spec.types.existentials.packing.legality-2)
cannot give every witness; a `pack` all of whose witnesses the value's type already gives is an error that
suggests removing it, so that a written `pack` always marks a witness the reader cannot see in the value. A `pack` with no expected
existential type is an error.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Packing is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Packing is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Opening

[A **type-binder pattern** `<T> p` opens an existential](#spec.types.existentials.opening.legality-1): it binds the
hidden parameter to a fresh name and matches `p` against the body. It is a pattern, so it is written wherever a pattern
is, at the top or at a sub-pattern: `let <T> v := x;`, a `match` arm, `for (<T> s in shapes)`. A `let` without a binder
does not open: `let v := shape;` moves the package. [The name is fresh, and cannot leave its
scope](#spec.types.existentials.opening.legality-2). [What `v` is follows the access to the matched
value](#spec.types.existentials.opening.legality-3); [an exclusive opening keeps its
loan](#spec.types.existentials.opening.legality-4).

<!-- doc-example: skip reason="pending: metel-core#2554 the type-binder pattern is not yet implemented" -->
```metel
fun total(shapes: &List<Box<Dyn<Shape>>>) -> f64 {
    var sum := 0.0;
    for (<T> s in shapes) { sum += s.area(); }   // a fresh T for each element
    sum
}

fun reset(pkg: &var exists<T: Step> .{ .state: T, .steps: i64 }) {
    let <T> .{ .state, .steps } := pkg;          // opens and destructures: `state: &var T`
    *steps = 0;
}
```

<details>
<summary>Formal rules</summary>

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Packing is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.opening.legality-1}

```text
Pattern → "<" ( IDENTIFIER | LIFETIME | "_" ) ">" Pattern    // a further alternative
```

A type-binder pattern matches a value whose type is an existential, binds the hidden parameter to the written name,
a type `<T>` or a brand `<'b>`, or to no name for `<_>`, and matches the inner pattern against the body with that name
in place of the parameter. It is irrefutable. The name's scope is that of the inner pattern's bindings: the rest of
the block for `let` and `var`, the arm for `match`, one iteration for `for`. Inside it, the bounds of the hidden
parameter are known of the name, and nothing else is. A `let` or `var` whose pattern has no binder does not open, with
one exception: a single-name pattern whose initializer has a brand existential type opens it, as `let <'n> n := ..`
for the binding `n`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="The type-binder pattern is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0274](../../../rfcs/3-integrated/rfc-0274-existential-types.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: The type-binder pattern is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.opening.legality-2}

The opened name is fresh: it is equal only to itself, and it is not an inference variable. Opening twice gives two
names, even for the same value, so uses that need one type belong in one scope; two names opened from one value
through shared access may reach one owner, and are not counted as distinct. Nothing more can be learned of the hidden
type: there is no downcast and no run-time test of it. A result, a stored value or an assignment whose type mentions
the opened name outside its scope is an error, unless it is packed again by the
[escape judgment](#spec.types.existentials.packing.legality-3); for a `let`, the enclosing block's result does not
mention it. A borrowed opening keeps the original loan in the origin of everything it yields.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="The type-binder pattern is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: The type-binder pattern is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.opening.legality-3}

An opening follows the access to the matched value, by the pattern's ordinary binding rules. By value, a sized
existential is consumed and the pattern owns the body's parts. A `&` or `&var` to an existential is an existential of
a `&` or `&var` to its body ([rule](#spec.types.existentials.sized-and-unsized-existentials.legality-2)), so the
pattern binds a shared or exclusive reference into the body. Through `&var` the hidden value may be changed in place,
and not replaced by a value of another type. An existential that can be changed through shared access is not opened
in place: it is taken out first, or replaced as a whole.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="The type-binder pattern is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: The type-binder pattern is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.opening.legality-4}

Opening through `&var p` takes an exclusive loan of `p` that stays live while any value whose type mentions the opened
name is live and while any evidence from the opening is live, not only while the bound names are used. So after
`let <'a> a := &var p;`, a `Key<'a>` kept after the last use of `a` keeps `p` exclusively borrowed, and a second
exclusive opening of `p` while the key lives is a [borrow conflict](../ownership/borrow-checking.md). A shared opening
keeps a shared loan by the same rule.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="The type-binder pattern is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: The type-binder pattern is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.opening.legality-5}

Opening `b: P<exists<T: B> Body>` by value, for a pointer type `P` that implements
[`OwnsTarget`](box.md#spec.types.box.places-through-a-box.legality-1), such as `Box`, consumes `b` and binds `P<Body>`
for the fresh name: the pointer keeps owning the payload, and dropping it or [moving the payload
out](box.md#spec.types.box.moving-out.legality-1) follows `P`'s rules. A by-value method call through an object opens
its receiver this way ([rule](../declarations/aspects/dyn-aspect.md#spec.declarations.aspects.dyn-aspect.legality-7)). An unsized existential that is
not behind an owning pointer is not opened by value.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="The type-binder pattern is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: The type-binder pattern is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Ownership

[An owning existential knows how to destroy its parts](#spec.types.existentials.ownership.legality-1), and is
discarded only when its bounds allow it. [It is `Copy` or `Clone` when its facts give that for the whole
body](#spec.types.existentials.ownership.legality-2), and never when it hides an anchor.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.existentials.ownership.legality-1}

An existential that owns its value destroys it through its evidence, as the hidden value's own destruction does; no
bound is needed for that, and [drop checking](../ownership/borrow-checking.md#spec.ownership.borrow-checking.liveness.legality-2)
treats it as a type whose destruction is not known. It may be discarded only when its bounds give `T: Discard`, or when
it owns nothing of type `T`, by the rules for any type. Packing into an owning pointer moves the payload's destructor
and its obligations; a borrowing pack moves none, and the lender keeps them.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Existential types are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0274](../../../rfcs/3-integrated/rfc-0274-existential-types.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Existential types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.ownership.legality-2}

A sized existential is `Copy` or `Clone` when its facts give that for the whole body, not only for `T`:
`exists<T: Copy> .{ .state: T, .guard: Guard }` is `Copy` only when `Guard` is. An existential that hides an anchor is
neither. A pack that hides an opened anchor is an error when its target offers a way to duplicate the payload: a sized
existential with `Copy` or `Clone` among its facts, or `Dyn<A>` whose aspect requires `Clone`. Copying copies the
hidden value. An unsized existential is never `Copy` or `Clone`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Existential types are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Existential types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Borrowed existentials and conversions

`&var Box<exists<T: Shape> T>` is a slot that can hold any shape; `exists<T: Shape> &var T` is a reference to a value
of one hidden type, made from a borrow of any shape with no allocation. [They are different
types](#spec.types.existentials.conversions.legality-1). [An existential converts to one with fewer
facts](#spec.types.existentials.conversions.legality-2); inside another type, [only where the parameter is
covariant](#spec.types.existentials.conversions.legality-3) and the representation is kept.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.existentials.conversions.legality-1}

A reference to a slot of an existential type, such as `&var Box<exists<T: A> T>`, lets the holder store another hidden
type, so only a slot of that type is lent as one. An existential of a reference, `exists<T: A> &var T`, is made from a
borrow of any `T: A`, and the holder cannot store another type there. `&var (exists<T: A> T)` is the second form,
since an unsized value cannot be assigned through a reference. The existential keeps the origin and the access of the
borrow it holds, as outlives bounds on the hidden parameter.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Existential types are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0274](../../../rfcs/3-integrated/rfc-0274-existential-types.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Existential types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.conversions.legality-2}

An existential converts to one whose principal is a super-aspect of its own, without changing the hidden value, and
an outlives bound may be replaced by one whose origin contains it. Evidence is never added, and an outlives bound is
never dropped. A conversion that keeps the evidence table, replacing an outlives bound and upcasting a callable's
principal from `Call` to `CallMut` to `CallOnce`, applies inside covariant containers too. One that builds a smaller
table converts the pointer value, one pointer deep, as [unsizing](sized.md#spec.types.sized.unsizing.legality-2)
does: `List<Box<Dyn<A>>>` does not convert to a list of a super-aspect's objects, and a program maps the elements. A
change of a callable's parameter or result types never converts implicitly.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Existential conversions are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0274](../../../rfcs/3-integrated/rfc-0274-existential-types.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Existential conversions are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.conversions.legality-3}

`W<E1>` converts to `W<E2>` by the previous rule only when each parameter of `W` that differs is covariant. A type
parameter is covariant when every use of it is by value in a field, behind `&`, in `Box`, or in a covariant parameter
of another type, and invariant when any use is behind `&var`, in a function type's parameter or result, in an aspect
argument or a projection, or in an invariant parameter of another type. A parameter used nowhere is covariant;
recursive declarations are solved together, starting from covariant; a native or opaque host type is invariant in each
parameter unless its declaration says otherwise. Anchors keep their own variance, and an opened anchor is invariant.
Behind `&var`, `&var Box<E1>` does not convert to `&var Box<E2>`, since the holder could store a box without the
dropped fact.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Variance is not yet computed." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0274](../../../rfcs/3-integrated/rfc-0274-existential-types.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Variance is not yet computed._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Sized and unsized existentials

[An existential is sized only when its body's layout is the same for every
witness](#spec.types.existentials.sized-and-unsized-existentials.legality-1): `exists<T: A> &T` is sized,
`exists<T: A> T` is unsized and used behind a pointer. [A pointer to an existential is an existential of a
pointer](#spec.types.existentials.sized-and-unsized-existentials.legality-2), and carries the evidence as its
metadata. [A hidden type is sized unless the binder says `~Sized`](#spec.types.existentials.sized-and-unsized-existentials.legality-3).
[Some existentials carry no evidence at all](#spec.types.existentials.sized-and-unsized-existentials.legality-4): a
brand existential such as `exists<'b> Arena<'b>`, and one such as `exists<T> .{ .item: &T, .len: i64 }` whose bounds
name no aspect and whose body holds the hidden type only behind references. They have exactly the representation of
their body, so hiding the type costs nothing at run time.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.existentials.sized-and-unsized-existentials.legality-1}

`exists<T: B> Body` is sized when `Body` has one size and alignment for every type that satisfies `B`: when it holds
`T` only behind references, or not at all. It is [unsized](sized.md#spec.types.sized.unsized-types.legality-1) when
`Body` holds `T` by value, directly or in a field, or a projection of `T` whose size depends on the witness, unless a
bound fixes the projection to one type. A sized existential stores its evidence in the value beside its body; an
unsized one is used behind a pointer, which carries it.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Existential types are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0274](../../../rfcs/3-integrated/rfc-0274-existential-types.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Existential types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.sized-and-unsized-existentials.legality-2}

For every pointer type `P` that implements `CoerceUnsized`, `P<exists<T: B> Body>` is `exists<T: B> P<Body>`, with the
same representation, when `B` proves `T` sized. The pointer is the address of the hidden value and a table, its
[metadata](sized.md#spec.types.sized.pointers-to-unsized-values.legality-1): the evidence for the bound, and the size,
alignment and destructor of the whole packed body. No program names or reads the table. A pointer to an unsized
existential may be borrowed and reborrowed, which passes the table on, and opened.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Existential types are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Existential types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.sized-and-unsized-existentials.legality-3}

A hidden parameter has the default aspects unless its binder suppresses them, so `exists<T: Shape> T` hides a sized
type and packing a `[i64]` into it is an error. A default aspect is a fact about the hidden type and is not one of the
existential's own. `exists<T: Display + ~Sized> &T` is a sized existential of one layout whatever is packed: the table,
the address and one metadata word, which a sized hidden type leaves unused. It is packed and opened as a value, and
opening gives a `&T` for a fresh `T: Display + ~Sized`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Existential types are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Existential types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.existentials.sized-and-unsized-existentials.legality-4}

An existential has no evidence when its bounds name no aspect, only outlives bounds and `~Sized`, and its body's size,
alignment and destructor are the same for every witness: each hidden parameter is a brand, or occurs in the body only
behind a reference. Such an existential has exactly the representation of its body, with nothing stored beside it or
in a pointer to it, and packing and opening it have no run-time effect. `exists<'b> Arena<'b>` is laid out as an
`Arena`. A body that owns its hidden type, as `exists<T> .{ .state: Box<T> }` does, needs the destructor of `T` and has
evidence, although it is sized.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Existential types are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Existential types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>
