---
sidebar_position: 13
---

# Dereference and library references

> **Pending** metel-core#848 anchors are not yet implemented, so no callable is generic over the anchor it is lent.

> **Pending** metel-core#2571 `Deref`, `DerefVar`, `Reborrow` and `CoerceShared` are not yet declared or used by the compiler.

A library type that holds a reference, such as a smart pointer, a guard or a view, is read and written through by
aspects of the standard library. The borrow checker reasons directly only about `&T` and `&var T`; a library type
holds those and borrows through them, so its origins are checked as any value's.

## `Deref` and `DerefVar`

```text
aspect Deref {
    type Target: ~Sized;
    fun deref(&self) -> &Self::Target;
}

aspect DerefVar requires Deref {
    fun deref_var(&var self) -> &var Self::Target;
}
```

With elided anchors the result borrows from `self`: `*rc` is valid while `rc` is borrowed, and a `deref_var` result
borrows its receiver exclusively while it is used.

[A selector or method call auto-dereferences through these aspects](#spec.ownership.dereference.deref-and-derefvar.legality-1):
when it needs a place of type `T` and the receiver's type has `Deref<Target = T>`, the compiler inserts `deref`, or
`deref_var` for an exclusive use. `rc.value` and `g.field = 3` need no special case. Through `&T` and `&var T`, auto-dereference
is a place projection `(*p).f`, not a call, so disjoint fields stay disjoint for the borrow checker.
[The base of an index looks through the same chain](#spec.ownership.dereference.deref-and-derefvar.legality-2), so a
list is indexed `list[i]` and a slice reference `s[i]`, as `(*s)[i]` is.

> **Pending** metel-core#2606 the base of an index does not yet look through `Deref`.

A value reached through several owners, such as an `Rc<T>`, gives `Deref` and not `DerefVar`: it is never changed
through an exclusive dereference, which would need a count check.

[An explicit `*x`](#spec.ownership.dereference.deref-and-derefvar.legality-1) on such a value is the same call: `*g` is
`*g.deref()`, or `*g.deref_var()` where the place is used exclusively, so `&var *g` lends a guard's target.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.dereference.deref-and-derefvar.legality-1}

Where a selector or method call needs a place of type `T` and its receiver's type is not a reference, is not known to
implement [`OwnsTarget`](../types/box.md#spec.types.box.places-through-a-box.legality-2), and implements
`Deref<Target = T>`, the receiver is replaced by a call of `deref`, or of `deref_var` when the use is exclusive, which
requires `DerefVar`. An explicit `*x` whose operand is such a value, and not of an `OwnsTarget` type, is `*x.deref()`, or `*x.deref_var()` when the use
is exclusive. Through `&T` and `&var T` the dereference is a place projection.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2571" reason="Deref and DerefVar are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0242](../../../rfcs/3-integrated/rfc-0242-library-defined-references-and-generalized-place-access.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2571: Deref and DerefVar are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.dereference.deref-and-derefvar.legality-2}

The base of an index `a[k]` is found along the chain of [method lookup](#spec.ownership.dereference.the-conversion-through-deref.legality-2),
a `deref_var` taken for an exclusive use, and stops at the first type the key indexes
([Indexing](../types/arrays.md#spec.types.indexing.legality-2)); each step counts towards the same dereference limit.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2606" reason="Indexing through Deref is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0124](../../../rfcs/3-integrated/rfc-0124-sequence-types-fixed-arrays-slices-and-the-growable-list.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2606: Indexing through Deref is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

A type that implements [`OwnsTarget`](../types/box.md#spec.types.box.places-through-a-box.legality-2), such as
`Box<T>`, is the exception: its target is a place of the value, as a field is, and `*b` and selectors denote that place
instead of a call of `deref`, so disjoint parts of the target can be borrowed at once. An explicit `b.deref_var()` stays
a call and borrows the whole box.

## The conversion through `Deref`

> **Pending** metel-core#2598 the compiler does not yet convert a reference through `Deref` where another reference is expected.

[A reference to a `Deref` type converts to a reference to its
target](#spec.ownership.dereference.the-conversion-through-deref.legality-1) where the target is expected, at the
positions where the [unsizing conversion](../types/sized.md#spec.types.sized.unsizing.legality-1) applies, and with
its limits. `&String` reaches `&str`, `&Box<T>` reaches `&T`, and `&List<T>` reaches `&[T]`, so `read(&name)` passes a
`String` to `fun read(t: &str)`. The steps repeat along the chain of `Target`s: `&String` reaches `&text_os` through
`str`. A value is never borrowed implicitly: `read(name)` is still a move of `name`, and an error.

[Method lookup follows the same chain](#spec.ownership.dereference.the-conversion-through-deref.legality-2) and takes
the first type that has the method, so a step added at the end of a chain never changes a call that already resolves.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.dereference.the-conversion-through-deref.legality-1}

At a position where the [unsizing conversion](../types/sized.md#spec.types.sized.unsizing.legality-1) applies, an
expression `p` of type `&P` where a `&U` is expected, with `P` not `U` and `P: Deref<Target = U>`, is `p.deref()`; `&var P`
where `&var U` is expected is `p.deref_var()`, which needs `DerefVar`; and `&var P` where `&U` is expected is
`(&*p).deref()`. The steps repeat while the types differ, following `Target`s, and stop at the first type that is
expected. The chain is bounded by the implementation's dereference limit, shared with method lookup, and reaching it
is an error that names the chain. The result borrows what the reference it starts from borrows. A value that is not a
reference is never borrowed by this conversion.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="The conversion through Deref is not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0277](../../../rfcs/3-integrated/rfc-0277-strings-and-string-literals.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: The conversion through Deref is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.dereference.the-conversion-through-deref.legality-2}

A method call looks for the method along the chain of its receiver: the receiver's own type, the target of a built-in
reference `&T` or `&var T` as a place projection, the target of an
[`OwnsTarget`](#spec.ownership.dereference.deref-and-derefvar.legality-1) type as a place, and the `Target` of a `Deref`
type, repeated in that order from each type reached. It takes the first type that has the method; at each step the
candidates are found as for that type. So for `s: &String`, `s.as_bytes()` is `str`'s, found before `text_os`'s. The
chain is bounded by the same dereference limit, and reaching it is an error that names the chain.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2598" reason="The conversion through Deref is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2598: The conversion through Deref is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Acting like a reference

A reference can do three more things than be read through, and a library type that should be used like one needs
each of them:

| Ability | What it gives |
|---|---|
| `Reborrow` | Passing the value lends it for the call instead of moving it, as a `&var T` argument does |
| `CoerceShared` | The value is usable where its shared counterpart is expected, as `&var T` is where `&T` is |
| Projection | Borrowing one field through the value gives the same kind of value over that field |

[`Reborrow` and `CoerceShared` are markers the compiler checks](#spec.ownership.dereference.acting-like-a-reference.legality-1):
`extend<'a, T> View<'a, T>: Reborrow;` has no body. The compiler accepts it for a type covariant in one anchor, with
no drop glue, whose fields are each `Copy` or reborrowed, or shared for `CoerceShared`, which names the shared
counterpart. The conversion it inserts copies the `Copy` fields and reborrows the others under the ordinary borrow
rules, so a live shared view suspends writes through the source's exclusive field, so no user code runs at a conversion the source does not show. A type
with a destructor, such as a guard, cannot be marked: the reborrowed copy would release what the original still
holds. A guard is lent through its target, `bump(&var *g)`.

A type that should be projected, such as a lock's guard, can offer projection as a `map` method, which lends the
target to a function and returns the same kind of value over the reference that function returns. The function's
type is a [callable generic over the anchor it is lent](../functions/callable-types.md#spec.functions.callable-types.legality-15),
`once fun(&var T): &var U`, so the reference it returns borrows through the target it was lent and from nothing else; `U` may carry anchors of its
own.
This is an illustration of what the callable type allows; the spec declares no guard type with `map`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.dereference.acting-like-a-reference.legality-1}

An implementation of `Reborrow` or `CoerceShared<S>` has no body. Its type must be covariant in exactly one anchor
parameter and have no drop glue, and it must be a struct. For `Reborrow`, each field must be `Copy` or a type that is reborrowed (a `&var`
reference or a `Reborrow` type). For `CoerceShared<S>`, `S` must be a struct with no drop glue and the same fields by
name, and each field must be a `Copy` field of the same type as `S`'s field of that name, a `&var('a) U` where that
field is `&('a) U`, or a type that implements `CoerceShared` to that field's type. Passing a `Reborrow` value where its type is expected
reborrows it field by field instead of moving it; a `CoerceShared<S>` value is usable where `S` is expected.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2571" reason="Reborrow and CoerceShared are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0242](../../../rfcs/3-integrated/rfc-0242-library-defined-references-and-generalized-place-access.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2571: Reborrow and CoerceShared are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Guards

A guard is an ordinary value that holds a reference and does something when it is dropped: a lock guard releases its
lock. It is stored, returned and passed on like any value with an origin, and released early with `discard(guard)`. A
guard is `Discard` unless a leak would make its library unsound; a lock or a count that is leaked stays held, which is
a deadlock or a run-time failure, not undefined behaviour. A place that needs code after it changes is offered as a
method returning a guard that dereferences to the place and does the follow-up when dropped.
