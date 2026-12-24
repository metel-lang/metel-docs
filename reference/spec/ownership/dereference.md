---
sidebar_position: 13
---

# Dereference and library references

> **Pending** metel-core#848 anchors are not yet implemented, so a guard's `map` projection is not yet declared.

> **Pending** metel-core#2571 `Deref`, `DerefVar`, `Reborrow` and `CoerceShared` are not yet declared or used by the compiler.

A library type that holds a reference, such as a smart pointer, a guard or a view, is read and written through by
aspects of the standard library. The borrow checker reasons directly only about `&T` and `&var T`; a library type
holds those and borrows through them, so its origins are checked as any value's.

## `Deref` and `DerefVar`

```text
aspect Deref {
    type Target;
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

A value reached through several owners, such as an `Rc<T>`, gives `Deref` and not `DerefVar`: it is never changed
through an exclusive dereference, which would need a count check.

[An explicit `*x`](#spec.ownership.dereference.deref-and-derefvar.legality-1) on such a value is the same call: `*g` is
`*g.deref()`, or `*g.deref_var()` where the place is used exclusively, so `&var *g` lends a guard's target.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.dereference.deref-and-derefvar.legality-1}

Where a selector or method call needs a place of type `T` and its receiver's type is not a reference and implements
`Deref<Target = T>`, the receiver is replaced by a call of `deref`, or of `deref_var` when the use is exclusive, which
requires `DerefVar`. An explicit `*x` whose operand is such a value is `*x.deref()`, or `*x.deref_var()` when the use
is exclusive. Through `&T` and `&var T` the dereference is a place projection.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2571" reason="Deref and DerefVar are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0242](../../../rfcs/3-integrated/rfc-0242-library-defined-references-and-generalized-place-access.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2571: Deref and DerefVar are not yet implemented._</span>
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

[Projection is a `map` method of each type](#spec.ownership.dereference.acting-like-a-reference.legality-2), which
lends the target to a function and returns the same kind of value over the reference that function returns:
`fun map<U>(self, f: once fun(&var T): &var U) -> MappedGuard<'m, T, U>`, whose callback is generic over the anchor of
the reference it is lent.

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

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2571: Reborrow and CoerceShared are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.dereference.acting-like-a-reference.legality-2}

A guard's projection `map` takes `once fun(&var T): &var U`, a callback generic over the anchor of the reference it
is lent, and calls it at the loan of the guard's target; the mapped guard holds the result. It is a standard-library
primitive with a trusted body: the mapped guard keeps the lock and the target together, gives access to the target
only through itself, and releases the lock exactly once.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0242](../../../rfcs/3-integrated/rfc-0242-library-defined-references-and-generalized-place-access.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Guards

A guard is an ordinary value that holds a reference and does something when it is dropped: a lock guard releases its
lock. It is stored, returned and passed on like any value with an origin, and released early with `discard(guard)`. A
guard is `Discard` unless a leak would make its library unsound; a lock or a count that is leaked stays held, which is
a deadlock or a run-time failure, not undefined behaviour. A place that needs code after it changes is offered as a
method returning a guard that dereferences to the place and does the follow-up when dropped.
