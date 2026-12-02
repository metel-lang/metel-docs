---
sidebar_position: 12
---

# Generics

Types and functions can be parameterized with `<T>` syntax.

```metel
struct Stack<T> {
    items: [T],
}

fun first<T>(arr: [T]) -> Option<T> {
    if (arr.len() == 0) {
        return None;
    }
    return Some(value = arr[0]);
}

fun main() -> i64 {
    let stack := Stack(items = [1, 2, 3]);
    match (first(stack.items)) {
        Some { value } => value,
        None => 0,
    }
}
```

## Generic scope in methods

> **Pending** metel-core#2254

A method may [reuse an enclosing generic name](#spec.types.generics.method-generic-scope.legality-1). In
`extend<T> Box<T> { fun independent<T>(&self, value: T) -> T { value } }`,
a `Box<i64>` can call `independent(true)` and get a `boolean`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.generics.method-generic-scope.legality-1}

Within an `extend` block, a method's generic parameters are in scope in its signature,
including parameter bounds and its `where` clause, and in its body. A method generic shadows
an enclosing generic of the same name. The receiver and `Self` use the target resolved in the enclosing `extend` block's
scope. These rules apply to both type parameters and row binders. Resolve the name before
checking its kind.

<!-- rfc.py:last_reviewed 25b730ec4eaae84e0bcc69dfe5b219d5596c07c4 -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (2)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDEyIiwiY29sIjpudWxsLCJjb250YWlucyI6ImRvZXMgbm90IG1hdGNoIHRoZSBzaWduYXR1cmUgZGVjbGFyZWQgYnkgYXNwZWN0IiwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibWV0aG9kX2dlbmVyaWNfZG9lc19ub3RfY2hhbmdlX3RoZV9pbXBsZW1lbnRlZF9hc3BlY3QubXRsIiwic291cmNlIjoiYXNwZWN0IFBpY2s8QT4ge1xuICAgIGZ1biBpbmRlcGVuZGVudDxVPihzZWxmLCBhOiBBLCBkOiBVKSAtPiBVO1xufVxuc3RydWN0IEJveDxUPiB7IHZhbHVlOiBUIH1cbmV4dGVuZDxUPiBCb3g8VD46IFBpY2s8VD4ge1xuICAgIGZ1biBpbmRlcGVuZGVudDxUPihzZWxmLCBhOiBULCBkOiBUKSAtPiBUIHsgZCB9XG59XG5mdW4gbWFpbigpIHt9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL3R5cGVjaGVja2luZy9nZW5lcmljcy9tZXRob2RfZ2VuZXJpY19kb2VzX25vdF9jaGFuZ2VfdGhlX2ltcGxlbWVudGVkX2FzcGVjdC5tdGwiLCJuYW1lIjoibWV0aG9kX2dlbmVyaWNfZG9lc19ub3RfY2hhbmdlX3RoZV9pbXBsZW1lbnRlZF9hc3BlY3QubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1ldGhvZF9nZW5lcmljc19zaGFkb3dfdGhlX2VuY2xvc2luZ19pbXBsLm10bCIsInNvdXJjZSI6ImFzcGVjdCBSZWFkIHsgZnVuIHJlYWQoJnNlbGYpIC0+IGk2NDsgfVxuc3RydWN0IE51bWJlciB7IG46IGk2NCB9XG5leHRlbmQgTnVtYmVyOiBSZWFkIHsgZnVuIHJlYWQoJnNlbGYpIC0+IGk2NCB7IHNlbGYubiB9IH1cblxuc3RydWN0IEJveDxUPiB7IHZhbHVlOiBUIH1cbmV4dGVuZDxUOiBSZWFkPiBCb3g8VD4ge1xuICAgIGZ1biBpbmRlcGVuZGVudDxUPihzZWxmLCB2YWx1ZTogVCkgLT4gKFNlbGYsIGk2NCwgVCkgd2hlcmUgVDogQ29weSB7XG4gICAgICAgIGxldCBvd246IFQgOj0gdmFsdWU7XG4gICAgICAgIGxldCBudW1iZXIgOj0gc2VsZi52YWx1ZS5yZWFkKCk7XG4gICAgICAgIGxldCByZWNlaXZlcjogU2VsZiA6PSBzZWxmO1xuICAgICAgICAocmVjZWl2ZXIsIG51bWJlciwgb3duKVxuICAgIH1cbn1cblxuc3RydWN0IFJlcXVlc3Q8Li5SPiB7IGRhdGE6IC57IFIgfSB9XG5leHRlbmQ8Li5Sb3csIC4uUmVzdD4gUmVxdWVzdDxSb3c+IHdoZXJlIFJvdyA9IC4ueyAuaG9zdDogU3RyaW5nLCBSZXN0IH0ge1xuICAgIGZ1biBpbmRlcGVuZGVudDwuLlJvdz4oc2VsZiwgdmFsdWU6IFJlcXVlc3Q8Um93PikgLT4gKFNlbGYsIFN0cmluZywgUmVxdWVzdDxSb3c+KSB7XG4gICAgICAgIGxldCBob3N0IDo9IHNlbGYuZGF0YS5ob3N0LmNsb25lKCk7XG4gICAgICAgIGxldCBvd246IFJlcXVlc3Q8Um93PiA6PSB2YWx1ZTtcbiAgICAgICAgKHNlbGYsIGhvc3QsIG93bilcbiAgICB9XG4gICAgZnVuIHBsYWluPFJvdz4oc2VsZiwgdmFsdWU6IFJvdykgLT4gKFNlbGYsIFJvdykgeyAoc2VsZiwgdmFsdWUpIH1cbn1cbmV4dGVuZDxUPiBbVF0ge1xuICAgIGZ1biB3aXRoX2FyZ3VtZW50PFQ+KHNlbGYsIHZhbHVlOiBUKSAtPiAoU2VsZiwgVCkgeyAoc2VsZiwgdmFsdWUpIH1cbn1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IGJveCA6PSBCb3godmFsdWUgPSBOdW1iZXIobiA9IDExKSk7XG4gICAgbGV0IHJlc3VsdCA6PSBib3guaW5kZXBlbmRlbnQ6Ojxib29sZWFuPih0cnVlKTtcbiAgICBhc3NlcnQocmVzdWx0LjAudmFsdWUubiA9PSAxMSk7XG4gICAgYXNzZXJ0KHJlc3VsdC4xID09IDExKTtcbiAgICBhc3NlcnQocmVzdWx0LjIpO1xuXG4gICAgbGV0IHJlcXVlc3QgOj0gUmVxdWVzdChkYXRhID0gLnsgLmhvc3QgPSBcImFcIiB9KTtcbiAgICBsZXQgb3RoZXIgOj0gUmVxdWVzdChkYXRhID0gLnsgLmZsYWcgPSB0cnVlIH0pO1xuICAgIGxldCByZXN1bHQgOj0gcmVxdWVzdC5pbmRlcGVuZGVudChvdGhlcik7XG4gICAgYXNzZXJ0KHJlc3VsdC4xID09IFwiYVwiKTtcbiAgICBhc3NlcnQocmVzdWx0LjIuZGF0YS5mbGFnKTtcbiAgICBsZXQgcGFpciA6PSByZXN1bHQuMC5wbGFpbig1KTtcbiAgICBhc3NlcnQocGFpci4wLmRhdGEuaG9zdCA9PSBcImFcIik7XG4gICAgYXNzZXJ0KHBhaXIuMSA9PSA1KTtcblxuICAgIGxldCBwYWlyIDo9IFsxLCAyXS53aXRoX2FyZ3VtZW50KHRydWUpO1xuICAgIGFzc2VydChwYWlyLjBbMF0gPT0gMSk7XG4gICAgYXNzZXJ0KHBhaXIuMSk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9nZW5lcmljcy9tZXRob2RfZ2VuZXJpY3Nfc2hhZG93X3RoZV9lbmNsb3NpbmdfaW1wbC5tdGwiLCJuYW1lIjoibWV0aG9kX2dlbmVyaWNzX3NoYWRvd190aGVfZW5jbG9zaW5nX2ltcGwubXRsIn0="></details>
</details>
<!-- rfc.py:fixtures:end -->

</details>
