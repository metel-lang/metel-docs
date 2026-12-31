---
sidebar_position: 8
---

# Closure environments

> **Pending** metel-core#2638 closure environment types are not yet implemented; a closure literal still has its written function type.

[Each closure literal has a type of its own, its **environment**](#spec.functions.closures.legality-39), a struct whose
fields are its captures: `[x]` the value, `[&x]` a `&X`, `[&var x]` a `&var X`. The environment implements the callable
aspect of its capability, and has `Copy`, `Clone`, `Discard`, `Send` and `Sync` when a struct with those fields would.
Two literals have different types even when they are written the same. A closure packs into a
[written function type](../callable-types.md) where one is expected, and keeps its own type otherwise, so generic code
is compiled for the concrete closure.

[Two closures do not join to a common type](#spec.functions.closures.legality-40). In the branches of an `if` or the
elements of an array, they need [an expected type, which reaches each branch](../../types/type-inference.md#spec.types.type-inference.legality-4),
and a pointer, since a written function type is unsized:

<!-- doc-example: skip reason="pending: metel-core#2638 closure environment types" -->
```metel
fun main() {
    let inc := |x: i64| -> i64 { x + 1 };              // inc's own type
    let two := |x: i64| -> i64 { x * 2 };
    let pick: &fun(i64): i64 := if (true) { &inc } else { &two };   // each branch converts
    let both: [Box<fun(i64): i64>; 2] := [Box::new(inc), Box::new(two)];
    let bad := if (true) { inc } else { two };         // error: two closure types; give a type
    var g := |x: i64| -> i64 { x + 1 };
    g = |x: i64| -> i64 { x + 3 };                     // error: another closure's type; annotate `g`
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.functions.closures.legality-39}

Each closure literal introduces one environment type, per instantiation of every generic function and generic closure
binder around it that the environment depends on; its capability is solved once, on the definition, from the bounds
in force there, and the instantiations share it. Two literals have different types even when they are written the
same. Its fields are its captures: `[x]` the value, `[&x]` a `&X`, `[&var x]` a `&var X`, and `[name = expr]` the
value of the expression; they cannot be named outside the closure. An environment has `Copy`, `Clone`, `Discard`,
`Send` or `Sync` when a struct with the same fields would, and no other aspect without being asked. It is linear when
a capture is linear, and the linear class is applied first: a linear environment, or one declared `linear`, is never
`Copy` and never `Discard`. A `Copy` environment that is `once` packs into a reusable function type; one that is `var`
does not. A `linear` environment packs only into a `linear` function type. A diagnostic shows an environment by its
position and its written function type, `closure at main.mt:12 (fun(i64): i64)`, a form that cannot be written.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2638" reason="Closure environment types are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0275](../../../../rfcs/3-integrated/rfc-0275-closure-environments.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2638: Closure environment types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.functions.closures.legality-40}

Closure and function types have no join of their own. Values of two different closure or function types that flow
into one place, the branches of an `if` or `match`, the elements of an array literal, or one generic parameter given
two arguments, are an error unless the place has an expected type, which [reaches each
branch](../../types/type-inference.md#spec.types.type-inference.legality-4) and to which each value converts, such as
`&fun(A): B` or `Box<fun(A): B>`. The diagnostic suggests that type, with `&` or `Box::new` on each value. A `var`
binding has the type of its initializer, so assigning a closure of another type to it is the same error. A `let` bound
to one closure keeps that closure's own type.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2638" reason="Closure environment types are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0275](../../../../rfcs/3-integrated/rfc-0275-closure-environments.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2638: Closure environment types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>
