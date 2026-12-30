---
sidebar_position: 12
---

# Borrow checking

> **Pending** metel-core#847 the current interpreter does not check borrows; the checker is built in the new pipeline.

> **Gap** GAP-OWNERSHIP-005

A place may have any number of shared borrows or one exclusive borrow, never both. The borrow checker enforces this
over places and loans. A reference's [anchor](../types/anchors.md) names the loans it may hold, and the checker
decides, at each point of a body, which of them are still live and whether an access conflicts with one.

## Places and loans

A **place** is a root, a local, a parameter or a temporary, followed by projections: a field, a tuple position, a
dereference or an index. The move checker and the borrow checker are two analyses over this one notion of place.

[A **loan** is issued where a place is borrowed](#spec.ownership.borrow-checking.places-and-loans.legality-1), and
records the place and a mode:

| Issued by | Mode |
|---|---|
| `&p`, a `&self` receiver, a `[&p]` capture | shared |
| `&var p`, a `&var self` receiver, a `[&var p]` capture | exclusive |
| a borrow of a place converted to `&[T]` or `&var [T]` ([Sized and unsized types](../types/sized.md)) | the mode of the borrow |
| a library reference built on these ([Dereference](dereference.md)) | the mode of the reference it holds |

[A statically named field or tuple position is its own place](#spec.ownership.borrow-checking.places-and-loans.legality-2),
so `&var p.x` and `&var p.y` may both be live. A position a pattern binds is its own place, as a field is. An index
names the whole indexed value, a constant index included: `&var v[i]` and `&var pair[0]` borrow all of the value.
Computed boundaries need a splitting method. A type with a destructor may be partially borrowed, though not partially
moved: a borrow returns the value whole.

On a built-in place with std's keys an index is a place projection, whose loan is the base's and whose bounds are
checked at the access; through a `Deref` call or a key that is not std's it is a call that borrows its receiver
([Indexing](../types/arrays.md#spec.types.indexing.legality-3)).

<!-- doc-example: skip reason="pending: metel-core#847 borrow checking is not yet implemented" -->
```metel
struct Point { x: i64, y: i64 }

fun main() {
    var p := Point(x = 1, y = 2);
    let a := &var p.x;
    let b := &var p.y;     // fine: another field
    *a += 1;
    *b += 1;
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.borrow-checking.places-and-loans.legality-1}

Borrowing a place issues a loan of it. `&p`, a `&self` receiver and a `[&p]` capture issue a shared loan; `&var p`, a
`&var self` receiver and a `[&var p]` capture issue an exclusive loan.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0122](../../../rfcs/3-integrated/rfc-0122-borrow-checking.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.borrow-checking.places-and-loans.legality-2}

Distinct statically named fields and tuple positions of a value are distinct places, as are distinct positions bound by
one pattern. An index expression names the whole indexed value, whatever the index.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Liveness

[A loan is live](#spec.ownership.borrow-checking.liveness.legality-1) at a point when it was issued on some path to
that point, has not been killed since, and belongs to the origin of a value that is live there. A value is live from
where it is made to its last use, and not after it is moved. So a borrow lasts until its last use, not to the end of
a scope:

<!-- doc-example: skip reason="pending: metel-core#847 borrow checking is not yet implemented" -->
```metel
struct Counter { n: i64 }

extend Counter {
    fun bump(&var self) { self.n += 1; }
}

fun main() {
    var c := Counter(n = 0);
    let r := &var c;
    r.n = 1;              // r's last use
    let s := &var c;      // fine: no loan of `r` is live
    s.bump();
    c.bump();             // each `&var self` call's loan ends inside the call
    c.bump();
}
```

The check asks which loans are live at a point, rather than how long a reference lives. It accepts a reference
returned on one path of a `match` and unused on the others.

**A drop is a use.** [What dropping a value uses follows its type](#spec.ownership.borrow-checking.liveness.legality-2).
A type with a `deinit` of its own uses every anchor in its type, since the `deinit` may read any of its fields. A type
without one uses what dropping its fields uses, a reference or any type with no drop glue uses nothing, and a type
whose destruction is not known, a type parameter in generic code, an aspect object or a closure's environment, uses
every anchor in its type.

A value whose drop uses an anchor therefore keeps those loans live until it is dropped at
the end of its scope, though it is not used again; a type with no drop glue, such as `&T`, is dead at its last use.

**Copies share a loan.** [Copying a value copies the loans it holds](#spec.ownership.borrow-checking.liveness.legality-3):
a copied `&T`, a `&[T]` included, holds the same loan as the original, which stays live while any copy is.

**Storage drops its elements.** [The standard library's storage types are trusted to drop only their
elements](#spec.ownership.borrow-checking.liveness.legality-4): dropping a `Box<T>` or a `List<T>`'s element buffer,
in the global heap, uses what dropping its `T`s uses, and nothing else. A container built on them
without a `deinit` of its own is checked by its fields, so dropping a `List<&String>` uses no anchor. A type that
releases a resource keeps its `deinit` on a field whose type does not mention the elements, and stays precise:

<!-- doc-example: skip reason="pending: metel-core#847 borrow checking is not yet implemented" -->
```metel
struct PooledList<T> { items: List<T>, lease: PoolLease }   // PoolLease: Deinit returns a block to the pool

struct Watch<'a> { name: &('a) String }
extend<'a> Watch<'a>: Deinit { fun deinit(self) { log(self.name); } }   // dropping a Watch<'a> uses 'a

fun main() {
    var names: List<&String> := List::new();
    let s := String::from("ana");
    names.push(&s);
}   // `s` is dropped before `names`: accepted, since dropping `names` only drops `&String` values
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.borrow-checking.liveness.legality-1}

A loan is live at a point when it was issued on a path to that point, has not been killed on that path since, and is
in the origin of a value live at that point. A value is live from its creation to its last use, and is not live after it
is moved. A value whose only remaining use on a path is its drop is live there only for the anchors its drop uses
([legality-2](#spec.ownership.borrow-checking.liveness.legality-2)),
computed on each path from the places initialized there: after a partial move on that path, the fields not moved out,
and after a reinitialization, the whole value again.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0122](../../../rfcs/3-integrated/rfc-0122-borrow-checking.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.borrow-checking.liveness.legality-2}

Dropping a value is a use of the anchors its type's drop uses, decided where the drop is checked, in a generic body
before its type parameters are instantiated. The first of these clauses that applies decides:

1. For a storage type of the standard library: what [legality-4](#spec.ownership.borrow-checking.liveness.legality-4)
   states, whatever the declared types of its fields.
2. For a type that may have a `deinit` of its own, because an implementation of `Deinit` applies to it or could apply
   under some instantiation of the type parameters at that point: every anchor in the type at the `deinit`'s entry,
   then what dropping the fields still initialized when its body ends uses.
3. For a struct, tuple, record or array without one: the union of what dropping each field or element initialized on
   the path uses. For an enum without one, that union over every variant of its type, except that a value constructed
   as one variant on the path, and not assigned or borrowed exclusively since, uses that variant's. A `match` does not
   narrow it.
4. For a closure created by a literal in the body being checked, and not passed, returned, stored or converted since:
   the union of what dropping each capture it still owns uses, a reference capture using nothing. Once it is passed,
   returned, stored or converted, its environment is hidden and clause 6 applies.
5. For a type with no drop glue: nothing.
6. For a type whose destruction is not known (a type parameter, an aspect object, an existential, a function type, an
   opaque or native type with a host destructor): every free anchor in the type, its bounds' anchors included; an
   anchor quantified by a function type or `for<..>` within it is not free
   ([anchors](../types/anchors.md#spec.types.anchors.what-an-anchor-means.legality-2)). A type has
drop glue when its destruction does anything: it has a `deinit`, it is a native owner that releases storage, a field
has drop glue, or it holds by value a hidden type whose destruction is not known.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.borrow-checking.liveness.legality-3}

Copying a value that holds a loan gives the copy the same loan; the loan is live while any copy that holds it is.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0122](../../../rfcs/3-integrated/rfc-0122-borrow-checking.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.borrow-checking.liveness.legality-4}

Dropping a `Box<T>` or the element buffer of a `List<T>`, each in the global heap, uses what dropping the `T` values it
holds uses, and no other anchor. For a box, by the state of its target on the path: a whole target uses what dropping
the `T` uses; a residual uses what dropping the residual uses, by the
[dispatch rule for a narrowed residual](partial-moves/drop-dispatch.md#spec.ownership.drop-dispatch-against-a-narrowed-residual.dynamics-1), a `Deinit` that runs on it and the anchors of the fields
its receiver keeps included; and a target moved out uses nothing. These are trusted facts of the standard library's native implementations, not
checked against a body. A box or list whose allocator is not the global heap, or not known to be, is a type whose
destruction is not known ([legality-2](#spec.ownership.borrow-checking.liveness.legality-2), clause 6) until allocator
parameters are specified.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Assignments and kills

Writing through a reference (`*r = 1`) is a use of `r`'s loans, checked as a write to its referent; it kills nothing.
[Assigning a new value to a place `q`](#spec.ownership.borrow-checking.assignments-and-kills.legality-1) is checked
first as a write to `q`, and then kills the loans of places under `*q`, which were issued through the old value.

When `q` holds a reference, that write conflicts with live loans of `q` itself and of its prefixes, not with loans of
places under `*q`: those lie in the old referent, which the assignment does not touch. When `q` owns what lies under
it, the write conflicts with loans of places under it as any write does.

[A reborrow made before the assignment](#spec.ownership.borrow-checking.assignments-and-kills.legality-2) no longer
depends on the slot `q`, so `q` may be used again. It still holds the loans the old value held, so what the old value
pointed to stays borrowed:

<!-- doc-example: skip reason="pending: metel-core#847 borrow checking is not yet implemented" -->
```metel
fun main() {
    var x := 1;
    var y := 2;
    var q := &var x;
    let r := &var *q;     // r's origin: the loan of `*q`, and q's loan of `x`
    q = &var y;           // kills the loan of `*q` only
    x = 0;                // error: `x` is still borrowed through `r`
    *r = 1;
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.borrow-checking.assignments-and-kills.legality-1}

An assignment to a place `q` is a write to `q` and then kills every loan of a place under `*q`. When `q` has a
reference type, the write conflicts only with live loans of `q` and of its prefixes. An assignment `*s = v` to a slot
that holds a reference kills the loans of places under `**s` in the same way.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.borrow-checking.assignments-and-kills.legality-2}

Killing the loans under `*q` does not remove from a reborrow's origin the loans of the old value at `q` that the
reborrow holds.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Conflicts

[An access to a place conflicts with a live loan](#spec.ownership.borrow-checking.conflicts.legality-1) of an
overlapping place in a conflicting mode:

| Access | Conflicts with a live shared loan | with a live exclusive loan |
|---|---|---|
| read, copy, `&` | no | yes |
| write, `&var`, a `&var self` call | yes | yes |
| move, drop | yes | yes |

[A place is named by the path that reaches it](#spec.ownership.borrow-checking.conflicts.legality-2): `(*p).x` is
rooted at `p`, and is not resolved to the place `p` refers to. Two places overlap when they have the same root and one
is a prefix of the other. An access through a reference is authorized by the reference's own origin, so it is not
checked against that reference's loans. An access to the borrowed place by its own root is checked against them, for
as long as the reference is live. With `let p := &var pt;` live, `pt.y = 1` conflicts with `p`'s loan, and `p.y = 1`
does not.

Two exclusive borrows of one place in one call, `both(&var x, &var x)`, are both live at the call, and
[conflict](#spec.ownership.borrow-checking.conflicts.legality-1) in the caller.

**Two-phase borrows.** [An exclusive loan for a method receiver or for an argument written `&var p`](#spec.ownership.borrow-checking.conflicts.legality-3)
is reserved where it is evaluated and activated where the call starts. So `v.push(v.len())` is accepted, and
`f(&var x, &x)` is not: the shared argument is still live when the exclusive one activates.

A place cannot be moved from while it is borrowed, and a moved-from place cannot be borrowed.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.borrow-checking.conflicts.legality-1}

A read, a copy or a shared borrow of a place conflicts with a live exclusive loan of an overlapping place. A write, an
exclusive borrow, a `&var self` call, a move and a drop of a place conflict with every live loan of an overlapping
place. A conflict is rejected with `T0020`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0122](../../../rfcs/3-integrated/rfc-0122-borrow-checking.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.borrow-checking.conflicts.legality-2}

Two places overlap when they have the same root and one is a prefix of the other; a place reached through a
dereference is rooted at the reference it dereferences. An access rooted at a reference is not checked against the
loans in that reference's own origin.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.borrow-checking.conflicts.legality-3}

An exclusive loan issued for a method receiver, or for an argument written `&var p`, is reserved where it is evaluated
and activated where the call starts. At reservation it is checked as a shared loan; until activation the place may be
read and not written; at activation it is checked as an exclusive loan against every other loan live there. No other
loan is two-phase.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Reborrows

A reborrow borrows through a reference: `&*p`, `&var *p`, `&var p.field` where `p: &var T`, and passing a `&var T`
where a `&var` parameter is expected. [It issues a new loan of a place under `*p`](#spec.ownership.borrow-checking.reborrows.legality-1),
and the result's origin holds the new loan and `p`'s loans, so the reborrow is valid only while `p`'s loans are.

[A reborrow suspends the part it borrows](#spec.ownership.borrow-checking.reborrows.legality-2). While the new loan is
live, an access through `p` conflicts with it as for any place: with `let q := &var p.x;` live, `p.x` and `*p` are
unusable through `p`, and `p.y` is not. A function result whose anchor names an argument suspends what the anchor
names: `-> &var(p) T` all of `*p`, `-> &var(p.x, p.y) i64` only those fields.

[A call narrows its argument's loan only where the signature says so](#spec.ownership.borrow-checking.reborrows.legality-3).
A result's anchor is a union, and each entry adds to the result's origin on its own. An entry that names places under
a parameter adds, in place of the loan the call's own borrow `&var pt` issues, a loan of each corresponding place
under the argument, in the argument's mode. An anchor parameter adds what the call instantiates it with: in
`let r := id(&var x);` for `fun id(p: &var i64) -> &var i64`, the whole loan of `x`. An entry `&var(p.x, 'a)` adds
both, and narrowing one leaves the other whole.

Outside the result, the call relates origins as any flow does ([outlives](#outlives)). Where an anchor sits in an
invariant position of a parameter's type, such as a `&var` target, the caller's origin at that position is the
anchor itself. In `put(&var dst, &x)` for `fun put<'a>(dst: &var Option<&('a) i64>, x: &('a) i64)`, the reference
that `dst` holds has anchor `'a`, so it holds the loan of `x` and keeps `x` borrowed while `dst` is live, whatever
`put`'s body does. A loan ends when no live origin holds it.

When the argument is an existing reference `q`, rather than the call's own borrow, the result also holds `q`'s
origin, so what `q` borrows stays borrowed:

<!-- doc-example: skip reason="pending: metel-core#848 anchors and borrow checking are not yet implemented" -->
```metel
struct Point { x: i64, y: i64, z: i64 }

fun pick(flag: boolean, p: &var Point) -> &var(p.x, p.y) i64 {
    if (flag) { &var p.x } else { &var p.y }
}

fun main() {
    var pt := Point(x = 1, y = 2, z = 3);
    let r := pick(flag = true, p = &var pt);
    pt.z += 1;            // fine: `r` borrows only `pt.x` or `pt.y`
    *r += 1;
}
```

Each loan keeps its own mode, and a `&var` reached through a shared layer can be reborrowed only as `&`
([Writes through a shared layer](#writes-through-a-shared-layer)).

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.borrow-checking.reborrows.legality-1}

A borrow of a place under `*p`, and passing a `&var T` value `p` where a `&var` parameter is expected, reborrow
through `p`: the result's origin holds the new loan and every loan in `p`'s origin, and `p` is not moved.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0122](../../../rfcs/3-integrated/rfc-0122-borrow-checking.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.borrow-checking.reborrows.legality-2}

While a reborrow's loan of a place under `*p` is live, an access through `p` to an overlapping place conflicts with it
by the rules of [conflicts](#spec.ownership.borrow-checking.conflicts.legality-1).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.borrow-checking.reborrows.legality-3}

A call's result origin is the union of what each entry of the result's anchor adds. An entry that names places under a
parameter adds, for each, a loan of the corresponding place under the argument, in the argument's mode, in place of the
loan the call's own borrow of that argument issues; an entry naming the parameter itself adds a loan of the whole
argument place; an anchor parameter adds the origin the call instantiates it with. When the argument is an existing
reference rather than the call's own borrow, the result's origin also holds that reference's origin. Every other
origin is related by [outlives](#spec.ownership.borrow-checking.outlives.legality-1): an anchor in an invariant position
of a parameter's type, such as a `&var` target, equals the caller's origin at that position. A loan ends when no live
origin holds it.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Outlives

> **Pending** metel-core#848 anchors are not yet implemented, so no origin is checked across a function boundary.

Origins flow wherever a value does, and [each flow requires the source's loans to fit the destination](#spec.ownership.borrow-checking.outlives.legality-1):
an initialization or assignment to a type with a written anchor, a returned value, which flows into the result type,
an argument passed to a parameter, whose anchor
parameters are instantiated and whose `where 'a: 'b` and `T: 'a` bounds are checked at the call, and a borrow stored
into an aggregate, whose anchor parameter then holds the loan.

[A result's anchor may name only loans that outlive the call](#spec.ownership.borrow-checking.outlives.legality-2):
those in the parameters' origins. A loan of a local, a temporary or a by-value parameter ends at the return, so
returning it is an error. An anchor that names a place under a reference parameter, `&var(p.x, p.y) i64`, admits a
loan of a place rooted at `p` under one of those paths, together with `p`'s own origin.

Within a body every origin is inferred. At a function's boundary its anchor parameters are universal: the body may
assume only the bounds it declares.

[A call of an anchor-generic callable chooses its anchors for that call](#spec.ownership.borrow-checking.outlives.legality-3),
as a call of a generic function does, and what is chosen outside the callable's quantifier, such as a result type `R`
of the function that takes it, cannot mention them. With `fun apply<R>(s: &String, f: fun(&String): R) -> R`,
`apply(&name, |s| s.len())` is accepted, and `apply(&name, |s| s)` is rejected: `R` would be `&('s) String` for every
`'s`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.borrow-checking.outlives.legality-1}

Where a value flows into a place whose type has an anchor, by initialization, assignment, a return into the function's
result type, argument passing or a store into an aggregate, every loan and every [opened anchor](../types/anchors.md#spec.types.anchors.opened-anchors.legality-1) in the value's
origin must be in the destination's origin, and the bounds of the callee or the declaration must hold for the anchors
they are instantiated with.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0122](../../../rfcs/3-integrated/rfc-0122-borrow-checking.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.borrow-checking.outlives.legality-2}

A result's anchor may stand only for loans in the origins of the function's parameters and loans of places under a
reference parameter that it names, and a returned value's loans must be among those the result's anchor stands for.
An anchor parameter that appears in the result and in no parameter type stands for no loan, so the value returned
through it must borrow from nothing; at a call it is chosen by the use of the result, and holds no loan when no use
constrains it, as a [literal's text](../types/text.md#spec.types.text.string-literals.legality-4) does. Returning a loan of a
local, a temporary or a by-value parameter is rejected with `T0020`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.borrow-checking.outlives.legality-3}

A call of a value whose type quantifies anchors chooses them for that call, and is then checked as a call of the
instantiated signature: the arguments' loans fit the chosen anchors, and the result holds the loans its instantiated
type names, narrowed as [reborrows.legality-3](#spec.ownership.borrow-checking.reborrows.legality-3) says, so a call
through `fun(&String): i64` keeps no loan in its result. The caller proves the quantifier's implied bounds for the anchors it chooses. A
type parameter or result written outside the quantifier is chosen for the whole call of the function that takes the
callable, before the quantifier is instantiated, and cannot mention a quantified anchor; a flow that would make it do
so is an error, through an aspect object or a captured closure alike: packing a closure keeps the loans of its
environment in its own anchor, so a boxed closure that captures the argument does not fit an outer `R`, while a
result type that names the chosen anchor may return it.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0303](../../../rfcs/3-integrated/rfc-0303-anchor-generic-callable-types.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Writes through a shared layer

[A place reached through a `&T` layer is not writable](#spec.ownership.borrow-checking.writes-through-a-shared-layer.legality-1),
whatever lies beneath it. It cannot be assigned, borrowed as `&var`, or used as the receiver of a `&var self` method,
through any number of reference layers. Reading through the layers is unchanged, and a `&var` reached this way can be
reborrowed as `&`. `&T` is `Copy`, so if writing through `& &var T` were allowed, copying the outer reference would give
any number of writers.

<!-- doc-example: skip reason="pending: metel-core#847 the current interpreter accepts a write through a shared outer layer" -->
```metel
fun poke(r: &&var i64) {
    **r = 5;              // error: `*r` is reached through `&`
}

fun main() {}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.borrow-checking.writes-through-a-shared-layer.legality-1}

A place whose path dereferences a shared reference cannot be assigned, borrowed with `&var`, or used as the receiver
of a `&var self` method. It may be read and borrowed with `&`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="The current interpreter accepts an exclusive access through a shared outer layer." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0122](../../../rfcs/3-integrated/rfc-0122-borrow-checking.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: The current interpreter accepts an exclusive access through a shared outer layer._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Closures

A closure's environment is a value whose fields are its captures, so the rules above apply to it as to a struct.
[A `[&x]` or `[&var x]` capture is a loan of `x`](#spec.ownership.borrow-checking.closures.legality-1) held in a
field of the environment, live while the closure is, until its last use or drop. A live `[&var x]` closure conflicts
with any other access to `x`; a live `[&x]` closure allows reads and `&x`, not writes or `&var x`. A `[&var x]` capture
the body never writes through draws a warning that offers `[&x]`.

[Calling a `var` closure borrows it exclusively for the call](#spec.ownership.borrow-checking.closures.legality-2). A
reentrant call, through the same closure or another one holding `[&var x]` to the same `x`, is two live exclusive
loans. An inner closure that borrows a by-value capture of an enclosing closure reborrows a field of the enclosing
environment, checked as any other reborrow. A returned closure carries its captures' anchors in its type.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.borrow-checking.closures.legality-1}

A `[&x]` capture issues a shared loan of `x` and a `[&var x]` capture an exclusive one, held by the closure value; an
inner closure's `[&s]` or `[&var s]` of an enclosing closure's by-value capture `s` reborrows the enclosing
environment's field. A `[&var x]` capture that the body never writes through draws a warning that offers `[&x]`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0122](../../../rfcs/3-integrated/rfc-0122-borrow-checking.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.borrow-checking.closures.legality-2}

Calling a `var` closure issues an exclusive loan of the closure for the duration of the call; a call that reenters it
while that loan is live is rejected with `T0020`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented; re-entry is caught at run time." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented; re-entry is caught at run time._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Diagnostics

[Every borrow error names two program points and one binding](#spec.ownership.borrow-checking.diagnostics.legality-1):
where the conflicting loan was issued, where the conflict occurs, and the binding whose later use keeps the loan live.
An escape, such as returning `&local`, names instead the borrowed storage and where it ends.
No anchor the program did not write appears in it.

```text
[T0020] main.mtl:6:13: cannot borrow `x` as exclusive more than once
  `x` is already borrowed exclusively by `c`, created at main.mtl:5:13
  that borrow is still live because `c` is used again at main.mtl:9:20
  help: the borrow ends after its last use; move that use before line 6
```

A drop that keeps a loan live names the binding and says that its destructor runs at the end of its scope.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.borrow-checking.diagnostics.legality-1}

A `T0020` diagnostic attributes each loan to the binding that holds it, names where the loan was issued and where the
conflict or the escape occurs, and gives a `help:` line with a concrete edit. For a conflict it names the later use,
with its location, that keeps the loan live; for an escape, the borrowed storage and where it ends.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#847" reason="Borrow checking is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0122](../../../rfcs/3-integrated/rfc-0122-borrow-checking.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#847: Borrow checking is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>
