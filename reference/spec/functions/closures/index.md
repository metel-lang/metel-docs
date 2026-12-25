---
sidebar_position: 4
---

# Closures

> **Gap** GAP-FUNCTIONS-006

> **Gap** GAP-FUNCTIONS-007

Anonymous functions are [written with the `[captures]? once? var? |params| (-> ret)? { body }` form](capture-semantics.md#spec.functions.closures.legality-1):

```metel
fun main() -> i64 {
    let double := |x: i64| -> i64 { return x * 2; };
    return double(5);
}
```

A closure parameter may be annotated with an open record whose tail is anonymous
(`|p: .{ .x: i64, .. }| { p.x }`); the closure is then polymorphic in that row and accepts
records of different shapes ([open rows](../../types/generics/open-rows.md#spec.types.generics.open-rows.legality-5)).

[A stand-alone closure has no generics list](capture-semantics.md#spec.functions.closures.legality-28), so it cannot declare a row parameter, and a written
return annotation cannot name one: `|p: .{ .x: i64, R }| -> .{ .x: i64, R } { p }` is rejected
(`T0003`, undefined row variable `R`). Inside a generic function the closure uses the enclosing
function's `R`. When the return type is omitted it is inferred, and keeps the row of the argument:

<!-- doc-example: expect-fail reason="a stand-alone closure cannot name a row parameter -- the error is the point" -->
```metel
fun main() {
    let f := |p: .{ .x: i64, R }| -> .{ .x: i64, R } { p };
}
```

```metel
fun keep<..R>(r: .{ .x: i64, R }) -> i64 {
    let f := |p: .{ .x: i64, R }| -> .{ .x: i64, R } { p };
    return f(r).x;
}

fun main() {
    let f := |p: .{ .x: i64, .. }| { p };
    assert(f(.{ .x = 1, .y = 2 }).y == 2);
    assert(keep(.{ .x = 1, .y = 2 }) == 1);
}
```

A closure has one type. [A `let`-bound closure is used at the one type its uses fix](capture-semantics.md#spec.functions.closures.legality-26), and [a closure is never bound by a module-level `let`](capture-semantics.md#spec.functions.closures.legality-37), which declares a constant; a named function serves instead. Polymorphism is written or declared: a generic `fun`, a reference to one ([First-Class Functions](../first-class-functions.md)), or the open-record parameter above.

## Anchor-generic expected types

> **Pending** metel-core#848 anchors are not yet implemented, so a closure is not checked against an anchor-generic expected type.

[A closure checked against an anchor-generic function type](#spec.functions.closures.legality-38) treats the anchors
as universal: it may use a reference it is lent for the call and cannot keep it.

<!-- doc-example: skip reason="anchor syntax, not yet implemented" -->
```metel
var seen: List<&String> := List::new();
names.each([&var seen] |s: &String| { seen.push(s); });   // error: `s` may borrow for this call only
names.each(|s| println(s));                                // fine: used within the call
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.functions.closures.legality-38}

A closure literal checked against an expected type that quantifies anchors takes its signature from it, and its body
treats the quantified anchors as universal: it may assume only that a reference is valid for the call, so storing the
argument in a capture is an outlives error. A written parameter annotation is checked against the expected signature
with those anchors rigid. Inference under the binder may use them; nothing chosen outside it may: the closure's result
type as the callee fixes it, a capture's type, a variable declared outside the closure, or stored state.
Without an expected type, a reference type written in a parameter is quantified by
[elision](../../types/anchors.md#spec.types.anchors.elision.legality-3), and an unwritten result that carries an
anchor follows the same rule, counted over the anchors of the written parameter types: `let id := |p: &i64| { p };` is `fun<'s>(&('s) i64): &('s) i64`. This quantification is
declared by the written type, so legality-26's rule that unresolved types are not quantified does not apply to it. A
parameter whose reference type is
inferred only from the body gets one anchor that the literal's uses fix, as legality-26 fixes an unresolved type, and a result that
depends on such a parameter is inferred with it: `|p| { pass_ref(p) }` is not quantified.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0303](../../../../rfcs/3-integrated/rfc-0303-anchor-generic-callable-types.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

