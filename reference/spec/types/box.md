---
sidebar_position: 13
---

# Box

> **Pending** metel-core#2596 the compiler does not yet have `Box<T>` or the `OwnsTarget` aspect; the current interpreter keeps every value on the heap and has no owning pointer type.

`Box<T>` is the standard library's single-owner heap pointer, a [lang item](../attributes/lang-items.md). [It owns one
value in an allocation of the global heap](#spec.types.box.the-type.legality-1), drops it and frees the allocation when
it is dropped, and [holds its value the way a struct holds a field](#spec.types.box.places-through-a-box.legality-1):
`*b` is a place of `b`.

## The type

`Box::new(v)` allocates and moves `v` in; `Box::into_inner(b)` moves the value out and frees the allocation. A box is
never null and holds an initialized value whenever it is used as a whole. [A box is never `Copy`, and its ownership
class is that of its target](#spec.types.box.the-type.legality-2): a box of a linear value is linear, and `Box<T>` is
`Discard` exactly when `T` is.

<!-- doc-example: skip reason="pending: metel-core#2596 Box is not yet implemented" -->
```metel
struct Pair { left: String, right: String }

fun main() {
    let n := Box::new(42);
    let m := *n;                                   // i64 is Copy: a copy
    var b := Box::new(Pair(left = "a", right = "b"));
    b.right = "c";                                 // selectors reach through the box
    *b = Pair(left = "x", right = "y");            // the new value is stored before the old one drops
    let p := Box::into_inner(b);
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.box.the-type.legality-1}

`Box<T: ~Sized>` is the standard type with the lang key `box`. `Box::new(value: T) -> Box<T>`, for a sized `T`,
allocates on the global heap and moves `value` into the allocation; `Box::into_inner(b: Box<T>) -> T`, for a sized `T`,
consumes the box, moves its value out and frees the allocation. A box is never null.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2596" reason="Box is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0289](../../../rfcs/3-integrated/rfc-0289-owning-pointer-box.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2596: Box is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.box.the-type.legality-2}

`Box<T>` is never `Copy`. For the class computation of [ownership classes](../ownership/classes.md#spec.ownership.ownership-classes.legality-7)
its target counts as an owned field: `Box<T>` is affine when `T` is affine or `Copy`, linear when `T` is linear, and
`Discard` exactly when `T` is `Discard`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2596" reason="Box is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2596: Box is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.types.box.the-type.dynamics-1}

When the allocation in `Box::new` fails, the call [panics](../runtime.md#spec.runtime.panics.dynamics-1).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2596" reason="Box is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0289](../../../rfcs/3-integrated/rfc-0289-owning-pointer-box.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2596: Box is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Places through a box

[`Box` implements the marker aspect `OwnsTarget`](#spec.types.box.places-through-a-box.legality-1), which makes the
target of a value a place of that value, as a field is. Access follows the permission of the path to the box: through
`let b` the target is read and borrowed shared, through `var b` it is also written and borrowed exclusively, and
through `&Box<T>` and `&var Box<T>` as through `&T` and `&var T`. Selectors reach through a box as through a reference:
`b.x` is `(*b).x`. [Borrows of places under the target are loans of places of the
box](#spec.types.box.places-through-a-box.legality-2), so `&var b.left` and `&var b.right` can be held together.
[Writing `*b = v` stores the new value before dropping the old one](#spec.types.box.places-through-a-box.dynamics-1).

<!-- doc-example: skip reason="pending: metel-core#2596 Box is not yet implemented" -->
```metel
fun swap_names(b: &var Box<Pair>) {
    let l := &var b.left;                          // a loan of (*b).left
    let r := &var b.right;                         // a separate loan of (*b).right
    swap(l, r);
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.box.places-through-a-box.legality-1}

`OwnsTarget` is the marker aspect with the lang key `owns_target`, declared `aspect OwnsTarget requires DerefVar { }` by
the standard library, and `extend<T: ~Sized> Box<T>: OwnsTarget` is declared with it. An implementation outside the
standard library is [`T0045`](../../error-codes.md#t0045--misused-std-only-attribute-or-aspect-property). An
implementation is a trusted promise that the value owns its target alone; that the target does not move when the value
is moved; that the target's storage stays valid while the value owns it; that `deref`, `deref_var` and the place of
this section reach the same target; that the type is not `Copy` and lends its target only by the loans of this
section; and that dropping the value drops what of its target is still initialized and then releases its storage, as
its ownership or loan of the storage requires.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2596" reason="OwnsTarget is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0289](../../../rfcs/3-integrated/rfc-0289-owning-pointer-box.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2596: OwnsTarget is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.box.places-through-a-box.legality-2}

For a value `b` of a type known to implement `OwnsTarget`, a bound `P: OwnsTarget` included, `*b` is a place of `b`, as
a field is, and the operator `*b` and selector auto-dereference denote that place in place of the call of `deref` or
`deref_var` ([Dereference](../ownership/dereference.md#spec.ownership.dereference.deref-and-derefvar.legality-1)). A
borrow of `*b` or of a place under it is a loan of that place of `b`, and disjoint places under `*b` are disjoint
loans; while one lives, `b` is not moved, dropped or written as a whole. An explicit call of `deref` or `deref_var`
stays a method call and borrows the whole value. Reading `*b` as a value, for a sized target, copies a `Copy` target and
changes no state; otherwise it moves it; an unsized target is never read, moved or assigned as a whole
([rule](sized.md#spec.types.sized.unsized-places.legality-2)), which needs an owned path ([Moving out](#spec.types.box.moving-out.legality-1)). Writing through `*b`
needs a `var` path to the value or an `&var` reference to it.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2596" reason="OwnsTarget is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0289](../../../rfcs/3-integrated/rfc-0289-owning-pointer-box.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2596: OwnsTarget is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.types.box.places-through-a-box.dynamics-1}

`*b = v` evaluates `v` and the place `*b`, then takes out what of the old value is still initialized on the path taken,
stores `v` in the same allocation, and drops what it took out, so a panic in that drop leaves `v` in place. When `*b`
was moved out, the assignment only stores `v`. Dropping what was taken out needs it to be `Discard`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2596" reason="Box is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2596: Box is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Moving out

`*b`, and a place under it, moves out as a field does, by the [partial-move rules for nested
places](../ownership/partial-moves/narrowing.md#spec.ownership.narrowing.legality-8). [The whole target always may be
moved out](#spec.types.box.moving-out.legality-1), a linear one included; the box is then left with only its
allocation, and dropping it frees the allocation.

<!-- doc-example: skip reason="pending: metel-core#2596 Box is not yet implemented" -->
```metel
fun main() {
    var b := Box::new(Pair(left = "a", right = "b"));
    let l := b.left;              // *b : Pair.{ .right }; `b` is partially moved
    let r := *b;                  // r : Pair.{ .right }; `b` holds no value
    *b = Pair(left = l, right = r.right);   // `b` is whole again
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.box.moving-out.legality-1}

Moving the whole target `*b` out of a value of a type known to implement `OwnsTarget`, a box or a `P: OwnsTarget`, is
legal whatever the target's class. It is not a partial move of a nominal aggregate in the sense of
[ownership classes](../ownership/classes.md#spec.ownership.ownership-classes.legality-6): it transfers the target's
whole obligation. A value whose target is moved out on every path holds only its storage; dropping it releases the
storage, drops nothing and needs no `Discard`, in generic code too. The exception is the owner's own: every other
aggregate on the path keeps its restrictions, so moving `*s.b` out of a `s: Envelope<T>` needs `Envelope<T>` known
`Discard` and free of `Deinit`. Assigning `*b` refills it.
A box is used as a whole only when its target is definitely initialized, since `Box<T>` names a whole `T`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2596" reason="Box is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2596: Box is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Drop

[Dropping a box drops what of its target is still initialized and then frees the
allocation](#spec.types.box.drop.dynamics-1), once, wherever the box is dropped. Replacing the target frees nothing.
`Box<T>` has no `Deinit` that a program can call or replace. For the borrow checker, [dropping a box uses what dropping
what it holds uses](../ownership/borrow-checking.md#spec.ownership.borrow-checking.liveness.legality-4).

<details>
<summary>Formal rules</summary>

##### Dynamic Semantics {#spec.types.box.drop.dynamics-1}

Dropping a `Box<T>` drops the target, or the places of it still initialized on the path taken, and then frees the
allocation exactly once. The free belongs to the box's drop: at the end of a scope, as a temporary, as a discarded
argument and as an overwritten binding. Assigning `*b` frees nothing. Dropping a `Box<[T]>` drops its elements in
order before the free.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2596" reason="Box is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0289](../../../rfcs/3-integrated/rfc-0289-owning-pointer-box.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2596: Box is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Aspects

[`Box<T>` is `Clone` for a sized `Clone` target](#spec.types.box.aspects.legality-1), and forwards equality, order,
hashing and `Display` to its target where the target has them.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.box.aspects.legality-1}

`Box<T>: Clone` where `T: Clone` and `T` is sized; `clone` makes a new box holding a clone of the target, as
`Box::new` does. `Clone::clone` returns `Self`, a [sized-only
method](sized.md#spec.types.sized.the-sized-aspect.legality-6), so a box of an unsized target has no `Clone` from this
rule. `Eq`, `Ord`, `Hash` and `Display` are implemented for `Box<T>` where `T` has them, by the target's.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2596" reason="Box is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0289](../../../rfcs/3-integrated/rfc-0289-owning-pointer-box.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2596: Box is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Unsized targets

`Box` [implements `CoerceUnsized`](sized.md#spec.types.sized.pointers-to-unsized-values.legality-1), so
[`Box<[T; N]>` converts to `Box<[T]>`](#spec.types.box.unsized-targets.legality-1) by the
[unsizing conversion](sized.md#spec.types.sized.unsizing.legality-1). The array stays in place and the box carries its
length. `Box<str>` and `Box<text_os>`, owned texts, are built by the standard library rather than by `Box::new`, which
takes a sized value ([Text](text.md#spec.types.text.the-text-types.legality-2)). A `Box<[T]>` has every
[sequence operation](arrays.md#spec.types.sequence-operations.legality-1) through its target and is indexed `b[i]`;
`b.into_list()` turns it into a [`List<T>`](list.md#spec.types.list-storage.dynamics-1) keeping its allocation, and
`list.into_boxed_slice()` is the reverse.

> **Pending** metel-core#2606 `into_list`, `into_boxed_slice` and indexing a box without `*` are not yet implemented.

<!-- doc-example: skip reason="pending: metel-core#2596 Box is not yet implemented" -->
```metel
fun main() {
    let fixed: Box<[i64; 3]> := Box::new([1, 2, 3]);
    let s: Box<[i64]> := fixed;                    // the length 3 becomes the metadata
    assert((*s)[0] == 1);
    let part := &(*s)[0..2];                       // a &[i64] of length 2
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.box.unsized-targets.legality-1}

`extend<T: ~Sized> Box<T>: CoerceUnsized` is declared by the standard library. A `Box<[T; N]>` converts to a `Box<[T]>`
at the positions and with the limits of the [unsizing conversion](sized.md#spec.types.sized.unsizing.legality-1); the
conversion moves the source box, so a later use of it is an error and a live loan of a place under its target forbids
it. The address, provenance and anchors are kept, the target is not moved, and the metadata is the element count `N`,
zero included. `*b` for a `b: Box<[T]>` is an [unsized place](sized.md#spec.types.sized.unsized-places.legality-1), and
moving out through `*b` applies to a sized target only. Through a `var` path to the box an element may be assigned,
`(*b)[i] = v`, by the rule for an element behind `&var`
([unsized-places legality-2](sized.md#spec.types.sized.unsized-places.legality-2)): only when `T: Discard`, the new
value written before the old one drops.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2596" reason="Box is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0289](../../../rfcs/3-integrated/rfc-0289-owning-pointer-box.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2596: Box is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Recursive types

A type may contain itself through a box, which holds its target through an indirection: [`Box<Tree>` is not a
recursion by value](../modules/module-graph.md#spec.modules.checking-order.legality-4).

<!-- doc-example: skip reason="pending: metel-core#2596 Box is not yet implemented" -->
```metel
enum Tree {
    Leaf,
    Node { left: Box<Tree>, value: i64, right: Box<Tree> },
}
```

## Representation

[A box of a sized target is one pointer](#spec.types.box.representation.legality-1), never null and aligned for its
target, and a box of an unsized target is a pointer and its metadata. `Option<Box<T>>` has the size of `Box<T>`. The
target's address does not change while the box is moved.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.box.representation.legality-1}

A `Box<T>` of a sized `T` is one pointer, never null and aligned for `T`; a box of an unsized target is a pointer and
the target's metadata. `Option<Box<T>>` has the size of `Box<T>`, `None` using the null value. The address of the target
does not change while the box is moved. A box whose target has size zero allocates nothing: its pointer is an aligned,
non-null address that no allocation owns, the allocation and the free skip the allocator, and the target is still
created and dropped. Two such boxes may have the same address.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2596" reason="Box is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0289](../../../rfcs/3-integrated/rfc-0289-owning-pointer-box.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2596: Box is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>
