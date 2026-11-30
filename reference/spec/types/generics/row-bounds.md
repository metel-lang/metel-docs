---
sidebar_position: 14
---

# Row Bounds

## Row bounds

A bound written as a row accepts any type whose row carries at least the listed fields. The
row a bound sees is the type's *interface row*, its public fields, the same in every module
([Row extraction](row-extraction.md#spec.types.generics.row-extraction.legality-1)):

<!-- doc-example: skip reason="pending -- a row bound on a plain type parameter is still rejected without `record`" -->
```metel
fun squared_magnitude<T: .{ .x: f64, .y: f64, .. }>(p: &T) -> f64 {
    p.x * p.x + p.y * p.y
}
```

> **Pending** metel-core#2138 a struct satisfying a row bound through its public fields; the implementation accepts only records and anonymous records.

**The trailing `..` is load-bearing.** It stands for "and a rest I am not naming," and its
presence is what makes the bound *open*:

<!-- doc-example: skip reason="signatures only -- illustrates closed and open bounds" -->
```metel
fun g<T: .{ .x: f64 }>(p: &T)        // closed: T's public row is exactly `x`
fun h<T: .{ .x: f64, .. }>(p: &T)    // open:  T has at least a public `x`
```

A closed bound is exact about the public row only: it says nothing about private fields, and
grants no access to them.

**A field may omit its type** to constrain the label only — `.{ .x, .. }` means "carries an
`x`, whatever its type":

<!-- doc-example: skip reason="signatures only -- illustrates label-only entries" -->
```metel
fun f<T: .{ .x, .. }>(p: &T)            // has an `x` of some type
fun g<T: .{ .x, .y: f64, .. }>(p: &T)   // any-typed `x`, `f64` `y`
```

Negation reuses the `!` that bounds already accept, and is the **complement** of the positive
bound — just as `!Copy` means "does not implement `Copy`". It takes no `..`, since absence
has no rest to quantify over:

<!-- doc-example: skip reason="elided bodies -- illustrates negative bounds" -->
```metel
fun send<T: !{ .token }>(t: &T) -> i64 { … }          // carries no `token` at all
fun tag<T: !{ .id: String }>(t: &T) -> i64 { … }      // no `String`-typed `id`
```

Note the second form is satisfied by a type whose `id` is an `i64` — it does not have a
`String` `id`. Write `!{ .id }` for "no `id` of any type".

The bound may be written at the parameter or in a `where` clause; the two are equivalent:

<!-- doc-example: skip reason="signatures only" -->
```metel
fun f<T: .{ .x: f64, .. }>(p: &T) -> f64
fun g<T>(p: &T) -> f64 where T: .{ .x: f64, .. }
```

A struct satisfies a bound through its public fields. The same struct satisfies the same
bounds in every module, including its own: a private field never counts.

<!-- doc-example: skip reason="pending -- structs do not satisfy row bounds in the implementation yet" -->
```metel
struct Point { pub x: f64, pub y: f64 }
struct Session { pub token: String, user: String }

fun main() {
    assert(squared_magnitude(&Point(x = 3.0, y = 4.0)) == 25.0);
    assert(squared_magnitude(&.{ .x = 3.0, .y = 4.0 }) == 25.0);   // an anonymous record
}
```

## What a bound lets a body do

A bound on a type parameter describes fields the body may **see**, not fields it owns. Through
a bounded `T` a field can be read, copied when its type is `Copy`, or borrowed shared; it is
never moved out, assigned, or borrowed `&var`
([legality-11](#spec.types.generics.row-bounds.legality-11)). `T` may itself be a reference
(a reference's row is its referent's), a type with a `Drop` impl, or a type with private
linear fields, and the body is checked once for all of them.

<!-- doc-example: skip reason="pending -- illustrates the read-only rule on plain type parameters" -->
```metel
fun peek<T: .{ .name: String, .. }>(v: &T) -> &String { &v.name }   // OK: shared borrow
fun take<T: .{ .name: String, .. }>(v: T) -> String { v.name }      // error: moves out of `T`
fun poke<T: .{ .n: i64, .. }>(v: &var T) { v.n = 1; }               // error: assigns through `T`
```

A record pattern against a value of type `T` treats the value as a place: it always ends in
`..`, even under a closed bound, binds by copy or shared borrow, and leaves the value in place
([legality-7](#spec.types.generics.row-bounds.legality-7)). Naming a field the bound does not
list is rejected, `..` or not.

Code that moves or mutates fields works on an anonymous record through a row binder, whose
representation is its row ([Row binders](row-binders.md)): `fun take<..R>(v: .{ .name: String, R })`
owns its argument, and `fun set<..R>(v: &var .{ .n: i64, R })` writes through it.

## Interface and representation rows

Every nominal type has two rows. Its **interface row** is its public fields, the same
everywhere; its **representation row** is all of its fields, usable only where every one of
them is visible. An anonymous record's two rows coincide: it has no private fields, no brand
and no `Drop` impl.

| | Interface row | Representation row |
|---|---|---|
| Contents | public fields | every field |
| Where usable | everywhere | where every field is visible |
| Seen by | bounds on type parameters, row binders, row-conditional impl conditions | residuals written on a named type (`Handle.{ .fd }`, `Self.{ .fd, R }`), value spreads of a known type |
| Supports | reading, shared borrows, structural matching | moving, writing, narrowing, `Drop` receivers |

A requirement on a type the code does not know sees the interface row; one anchored on a type
the code names sees the representation row, and is legal only where that representation is
visible ([Modules — Visibility](../../modules.md#spec.modules.visibility.legality-3)). Matching never
depends on the module doing it, so a value conforms to the same bounds wherever it is used.

Public fields are part of a struct's interface: adding one widens what satisfies an open bound
and narrows what satisfies an exact one.

## What satisfies which bound

An **aspect** bound is opted into per aspect, by writing an implementation. A **row** bound is
satisfied by a type's public fields. Every struct is represented internally as `(brand, row)`
(see [Ownership — Narrowing](../../ownership/partial-moves/narrowing.md)); a bound sees the
public part of that row.

| | non-local aspect (`Display`) | local aspect | row bound |
|---|---|---|---|
| `struct` | yes, with an impl | yes, with an impl | yes, through its public fields |
| `enum` | yes, with an impl | yes, with an impl | an empty row — sums, not products |
| anonymous record | **no** — see below | yes, with an impl | yes |

A row bound does not grant an aspect. A struct with matching public fields satisfies the bound,
but receives no row-conditional implementation: only anonymous records match an impl whose
target is a structural row ([Implementing an aspect for a
record](implementing-an-aspect-for-a-record.md)).

An anonymous record has no owning module, so the orphan rule permits an implementation only
for an aspect local to the implementing module. Every standard-library aspect is non-local,
which means a program cannot implement one for an anonymous record, and `println("${r}")` works on one only through the standard
library's own row impls (`Display`, `Clone` and `Copy` for every record of such fields, see [Implementing an aspect for a
record](implementing-an-aspect-for-a-record.md)), printed as the [source form of the record](../records/projection.md#spec.types.anonymous-records.dynamics-3).
Auto-derived aspects are unaffected — `Send` and `Sync` are computed from field composition
rather than declared.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.generics.row-bounds.legality-1}

A row bound is written on an ordinary type parameter, at the parameter or in a `where`
constraint, and the two are equivalent. The `record` marker on a type parameter is retired:
writing `<record T>` or `where record T: …` is an error that suggests `<..R>` with `.{ R }`
for a parameter used as a row, or `<T>` with a bound where the argument's own type is kept.
`.{ .. }` alone is not a bound.

> **Pending** metel-core#2224 the implementation still accepts `<record T>` and `where record T: …`.

<!-- rfc.py:last_reviewed 7aae970193f94e38bc185aef533ec5db127b3c47 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0118](../../../../rfcs/4-implemented/rfc-0118-row-bounds.md), [rfc-0254](../../../../rfcs/3-integrated/rfc-0254-universal-row-extraction-and-retiring-record-parameters.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle">
<summary>Tested by (6)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6IjEyOV9ibG9ja19sb2NhbF9yZWNvcmRfcm93X2JvdW5kLm10bCIsInNvdXJjZSI6Ii8vIFJGQy0wMTIxIC8gbWV0ZWwtY29yZSMxMzA3OiBhIGJsb2NrLWxvY2FsIHJlY29yZCBrZWVwcyBpdHMgZGVjbGFyYXRpb25cbi8vIGlkZW50aXR5IHdoZW4gcGFzc2VkIHRvIGEgZ2VuZXJpYyByb3ctYm91bmRlZCBmdW5jdGlvbi5cblxuZnVuIG5lZWRzX2ZkPHJlY29yZCBUOiAueyAuZmQ6IGk2NCwgLi4gfT4odmFsdWU6IFQpIC0+IGk2NCB7XG4gICAgdmFsdWUuZmRcbn1cblxuZnVuIG1haW4oKSB7XG4gICAgcmVjb3JkIEhhbmRsZSB7IGZkOiBpNjQgfVxuICAgIGxldCBoYW5kbGUgOj0gSGFuZGxlKGZkID0gMyk7XG4gICAgYXNzZXJ0KG5lZWRzX2ZkKGhhbmRsZSkgPT0gMyk7XG4gICAgcHJpbnRsbihcIm9rXCIpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3Ivc3RydWN0cy8xMjlfYmxvY2tfbG9jYWxfcmVjb3JkX3Jvd19ib3VuZC5tdGwiLCJuYW1lIjoiMTI5X2Jsb2NrX2xvY2FsX3JlY29yZF9yb3dfYm91bmQubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6IjkzX3Jvd19ib3VuZHMubXRsIiwic291cmNlIjoiZnVuIGNsb3NlZF9vazxyZWNvcmQgVDogLnsgLng6IGk2NCwgLnk6IGk2NCB9PihfdmFsdWU6IFQpIC0+IGk2NCB7IDEgfVxuXG5mdW4gb3Blbl9vazxyZWNvcmQgVDogLnsgLng6IGk2NCwgLi4gfT4oX3ZhbHVlOiBUKSAtPiBpNjQgeyAyIH1cblxuZnVuIGxhYmVsX29ubHlfb2s8cmVjb3JkIFQ6IC57IC50b2tlbiB9PihfdmFsdWU6IFQpIC0+IGk2NCB7IDMgfVxuXG5mdW4gbWl4ZWRfb2s8cmVjb3JkIFQ6IC57IC50b2tlbiwgLnk6IGk2NCwgLi4gfT4oX3ZhbHVlOiBUKSAtPiBpNjQgeyA0IH1cblxuZnVuIHdoZXJlX21hcmtlcl9vazxUPihfdmFsdWU6IFQpIC0+IGk2NFxud2hlcmUgcmVjb3JkIFQ6IC57IC54OiBpNjQsIC4uIH0ge1xuICAgIDVcbn1cblxuZnVuIGFueV9yZWNvcmQ8cmVjb3JkIFQ+KF92YWx1ZTogVCkgLT4gaTY0IHsgNiB9XG5cbmZ1biBuZWdfdHlwZWRfb2s8cmVjb3JkIFQ6ICF7IC54OiBmNjQgfT4oX3ZhbHVlOiBUKSAtPiBpNjQgeyA3IH1cblxuZnVuIG5lZ19sYWJlbF9vazxyZWNvcmQgVDogIXsgLnogfT4oX3ZhbHVlOiBUKSAtPiBpNjQgeyA4IH1cblxuZnVuIG1haW4oKSB7XG4gICAgYXNzZXJ0KGNsb3NlZF9vaygueyAueCA9IDEsIC55ID0gMiB9KSA9PSAxKTtcbiAgICBhc3NlcnQob3Blbl9vaygueyAueCA9IDEsIC55ID0gMiwgLmV4dHJhID0gMyB9KSA9PSAyKTtcbiAgICBhc3NlcnQobGFiZWxfb25seV9vaygueyAudG9rZW4gPSBcImlkXCIgfSkgPT0gMyk7XG4gICAgYXNzZXJ0KG1peGVkX29rKC57IC50b2tlbiA9IHRydWUsIC55ID0gOSwgLmV4dHJhID0gMSB9KSA9PSA0KTtcbiAgICBhc3NlcnQod2hlcmVfbWFya2VyX29rKC57IC54ID0gMSwgLmV4dHJhID0gMiB9KSA9PSA1KTtcbiAgICBhc3NlcnQoYW55X3JlY29yZCgueyAuYW55dGhpbmcgPSAxIH0pID09IDYpO1xuICAgIGFzc2VydChuZWdfdHlwZWRfb2soLnsgLnggPSAxIH0pID09IDcpO1xuICAgIGFzc2VydChuZWdfbGFiZWxfb2soLnsgLnggPSAxIH0pID09IDgpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3Ivc3RydWN0cy85M19yb3dfYm91bmRzLm10bCIsIm5hbWUiOiI5M19yb3dfYm91bmRzLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJlY29yZF9ib3VuZF9pbmxpbmVfYW5kX3doZXJlX2NsYXVzZV9jb21iaW5lZC5tdGwiLCJzb3VyY2UiOiIvLyBSRkMtMDExOCBcdTAwYTcxOiB0aGUgYHJlY29yZGAgbWFya2VyIGFuZCBhIHJvdyBib3VuZCBtYXkgYmUgd3JpdHRlbiBhdCB0aGVcbi8vIGdlbmVyaWMgcGFyYW1ldGVyJ3Mgb3duIGRlY2xhcmF0aW9uIEFORCBzZXBhcmF0ZWx5IGluIGEgYHdoZXJlYCBjbGF1c2UgZm9yXG4vLyB0aGUgc2FtZSBwYXJhbWV0ZXI7IHRoZSB0d28gcG9zaXRpb25zIGNvbXBvc2UuIEFsc28gZXhlcmNpc2VzIFx1MDBhNzJhIChhIGJvdW5kXG4vLyBmaWVsZCwgYHhgLCBtYXkgb21pdCBpdHMgdHlwZSkgYW5kIFx1MDBhNzIgKGEgbmVnYXRpdmUgd2hlcmUtY2xhdXNlIGJvdW5kIGlzXG4vLyBlbmZvcmNlZCwgbm90IGp1c3QgcGFyc2VkKS5cbmZ1biBmPHJlY29yZCBUOiAueyAueCwgLnk6IGk2NCwgLi4gfT4odmFsdWU6IFQpIC0+IGk2NFxud2hlcmUgcmVjb3JkIFQ6ICF7IC56IH0ge1xuICAgIHZhbHVlLnlcbn1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IG9rIDo9IC57IC54ID0gXCJoaVwiLCAueSA9IDUgfTtcbiAgICBsZXQgcmVzdWx0IDo9IGYob2spO1xuICAgIGFzc2VydChyZXN1bHQgPT0gNSk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL3R5cGVjaGVja2luZy9nZW5lcmljcy9yZWNvcmRfYm91bmRfaW5saW5lX2FuZF93aGVyZV9jbGF1c2VfY29tYmluZWQubXRsIiwibmFtZSI6InJlY29yZF9ib3VuZF9pbmxpbmVfYW5kX3doZXJlX2NsYXVzZV9jb21iaW5lZC5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE2XzBfZG90dGVkX2xhYmVsc19uZWdhdGl2ZV9ib3VuZHNfdHVwbGVzX2FuZF9ibG9ja19sb2NhbF9pbXBscy5tdGwiLCJzb3VyY2UiOiIvLyB2MC4xNi4wIGludGVncmF0aW9uOiBkb3R0ZWQgcm93IGxhYmVscyB4IG5lZ2F0aXZlIHJvdy1ib3VuZCBlbnRyaWVzIHggdHVwbGVzIGFzIHJvd3MgeCBhIGJsb2NrLWxvY2FsIGltcGwgeCBmbG93IGFyZ3VtZW50c1xuLy8gb24gQ2xvbmUgYW5kIENvcHkuXG5zdHJ1Y3QgV3JhcHBlcjxUPiBkZXJpdmVzIENsb25lKFQpLCBDb3B5KFQpIHsgdmFsdWU6IFQgfVxuYXNwZWN0IERlc2NyaWJlIHsgZnVuIGRlc2NyaWJlKCZzZWxmKSAtPiBpNjQ7IH1cblxuZnVuIGZpcnN0PHJlY29yZCBSOiAueyAuMDogaTY0LCAhLnNlY3JldCwgLi4gfT4ocjogUikgLT4gaTY0IHsgci4wIH1cbmZ1biBuYW1lZDxyZWNvcmQgUjogLnsgLmlkOiBpNjQsICEuc2VjcmV0LCAuLiB9PihyOiBSKSAtPiBpNjQgeyByLmlkIH1cblxuZnVuIG1haW4oKSB7XG4gICAgY29weSBzdHJ1Y3QgTG9jYWwgeyBuOiBpNjQgfVxuICAgIGV4dGVuZCBMb2NhbDogRGVzY3JpYmUgeyBmdW4gZGVzY3JpYmUoJnNlbGYpIC0+IGk2NCB7IHNlbGYubiB9IH1cbiAgICBsZXQgdyA6PSBXcmFwcGVyKHZhbHVlID0gTG9jYWwobiA9IDEpLm4pO1xuICAgIGxldCB3MiA6PSB3O1xuICAgIGxldCB3MyA6PSB3O1xuICAgIGFzc2VydCh3Mi52YWx1ZSArIHczLnZhbHVlID09IDIpO1xuICAgIGxldCB0IDo9ICg0LCBcInNcIik7XG4gICAgYXNzZXJ0KGZpcnN0KHQpID09IDQpO1xuICAgIGxldCByIDo9IC57IC5pZCA9IDUsIC5sID0gTG9jYWwobiA9IDYpIH07XG4gICAgYXNzZXJ0KG5hbWVkKHIpID09IDUpO1xuICAgIGFzc2VydChyLmwuZGVzY3JpYmUoKSA9PSA2KTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2ludGVncmF0aW9uL3YwXzE2XzBfZG90dGVkX2xhYmVsc19uZWdhdGl2ZV9ib3VuZHNfdHVwbGVzX2FuZF9ibG9ja19sb2NhbF9pbXBscy5tdGwiLCJuYW1lIjoidjBfMTZfMF9kb3R0ZWRfbGFiZWxzX25lZ2F0aXZlX2JvdW5kc190dXBsZXNfYW5kX2Jsb2NrX2xvY2FsX2ltcGxzLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE2XzBfcm93X2JvdW5kc19vdmVyX2Zsb3dfc3RydWN0c19hbmRfY29weV9mdW5jdGlvbnMubXRsIiwic291cmNlIjoiLy8gdjAuMTYuMCBpbnRlZ3JhdGlvbjogbmVnYXRpdmUgcm93LWJvdW5kIGVudHJpZXMgeCBkZXJpdmF0aW9uIGFyZ3VtZW50cyB4IHRoZSBjb3B5IGZ1bmN0aW9uLXR5cGUgcXVhbGlmaWVyLlxuY29weSBzdHJ1Y3QgSWQgeyBuOiBpNjQgfVxuc3RydWN0IFdyYXBwZXI8VD4gZGVyaXZlcyBDbG9uZShUKSwgQ29weShUKSB7IHZhbHVlOiBUIH1cbmZ1biBkZXNjcmliZTxyZWNvcmQgUjogLnsgLmlkOiBJZCwgLm5hbWU6IFN0cmluZywgIS5zZWNyZXQsIC4uIH0+KHI6IFIpIC0+IGk2NCB7IHIuaWQubiB9XG5mdW4gYnVtcDxyZWNvcmQgUjogLnsgLmY6IGNvcHkgfGk2NHwgLT4gaTY0LCAhLnNlY3JldCwgLi4gfT4ocjogUiwgeDogaTY0KSAtPiBpNjQgeyAoci5mKSh4KSB9XG5mdW4gbWFpbigpIHtcbiAgICBsZXQgdyA6PSBXcmFwcGVyKHZhbHVlID0gMyk7XG4gICAgbGV0IHcyIDo9IHc7XG4gICAgbGV0IHczIDo9IHc7XG4gICAgYXNzZXJ0KHcyLnZhbHVlICsgdzMudmFsdWUgPT0gNik7XG4gICAgbGV0IHIgOj0gLnsgLmlkID0gSWQobiA9IDcpLCAubmFtZSA9IFwiblwiIH07XG4gICAgYXNzZXJ0KGRlc2NyaWJlKHIpID09IDcpO1xuICAgIGxldCBpbmM6IGNvcHkgfGk2NHwgLT4gaTY0IDo9IHx4fCB7IHggKyAxIH07XG4gICAgbGV0IHMgOj0gLnsgLmYgPSBpbmMsIC5rID0gMSB9O1xuICAgIGFzc2VydChidW1wKHMsIDEpID09IDIpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvaW50ZWdyYXRpb24vdjBfMTZfMF9yb3dfYm91bmRzX292ZXJfZmxvd19zdHJ1Y3RzX2FuZF9jb3B5X2Z1bmN0aW9ucy5tdGwiLCJuYW1lIjoidjBfMTZfMF9yb3dfYm91bmRzX292ZXJfZmxvd19zdHJ1Y3RzX2FuZF9jb3B5X2Z1bmN0aW9ucy5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE2XzBfc3ByZWFkc19kb3R0ZWRfbGFiZWxzX25lZ2F0aXZlX2JvdW5kc19hbmRfY29weV9mbG93cy5tdGwiLCJzb3VyY2UiOiIvLyB2MC4xNi4wIGludGVncmF0aW9uOiBkb3R0ZWQgbGFiZWxzIHggbmVnYXRpdmUgcm93IGJvdW5kcyBvdmVyIHJlY29yZHMgYW5kIHR1cGxlcyB4IHNwcmVhZCB0aGVuIHJlcGxhY2UgeCBmbG93IGFyZ3VtZW50cyBhbmRcbi8vIGNvcHkoVCkgeCBkZXJpdmVkIENsb25lIHggYSBibG9jay1sb2NhbCBpbXBsIHggYSBjb3B5IGZ1bmN0aW9uIHgga2V5d29yZCBjYWxscyB4IGEgQ29weSByZXNpZHVhbCB4IHVuZGVjaWRlZCBvd25lcnNoaXAuXG5hc3BlY3QgRGVzY3JpYmUgeyBmdW4gZGVzY3JpYmUoJnNlbGYpIC0+IGk2NDsgfVxuc3RydWN0IEJveGVkPFQ+IGRlcml2ZXMgQ2xvbmUoVCksIENvcHkoVCkgeyB2YWx1ZTogVCB9XG5zdHJ1Y3QgV3JhcHBlcjxUPiBkZXJpdmVzIENsb25lKFQpLCBDb3B5KFQpIHsgdmFsdWU6IFQgfVxuc3RydWN0IFRhZ2dlZDxUPiBkZXJpdmVzIENsb25lKC4uKSwgQ29weSguLikgeyBuOiBpNjQsIHZhbHVlOiBUIH1cblxuZnVuIHNjYWxlKGJ5OiBpNjQsIHg6IGk2NCkgLT4gaTY0IHsgYnkgKiB4IH1cbmZ1biBhcHBseTxyZWNvcmQgUjogLnsgLmY6IGNvcHkgfGk2NHwgLT4gaTY0LCAhLnNlY3JldCwgLi4gfT4ocjogUiwgeDogaTY0KSAtPiBpNjQgeyAoci5mKSh4KSB9XG5mdW4gZmlyc3Q8cmVjb3JkIFI6IC57IC4wOiBpNjQsICEuc2VjcmV0LCAuLiB9PihyOiBSKSAtPiBpNjQgeyByLjAgfVxuZnVuIHJlZ2VuPFQ6IENvcHk+KGI6IEJveGVkPFQ+LCByOiAueyAuazogaTY0IH0pIC0+IGk2NCB7XG4gICAgbGV0IGEgOj0gLnsgLi5yLCAuYiA9IGIgfTtcbiAgICBsZXQgYyA6PSAueyAuLnIsIC5iID0gYiB9O1xuICAgIGEuayArIGMua1xufVxuXG5mdW4gbWFpbigpIHtcbiAgICBzdHJ1Y3QgTG9jYWwgeyBuOiBpNjQgfVxuICAgIGV4dGVuZCBMb2NhbDogRGVzY3JpYmUgeyBmdW4gZGVzY3JpYmUoJnNlbGYpIC0+IGk2NCB7IHNlbGYubiB9IH1cbiAgICBsZXQgaW5jOiBjb3B5IHxpNjR8IC0+IGk2NCA6PSB8eHwgeyB4ICsgMSB9O1xuICAgIGxldCByIDo9IC57IC5mID0gaW5jLCAucCA9IEJveGVkKHZhbHVlID0gMSksIC53ID0gV3JhcHBlcih2YWx1ZSA9IDIpLCAuayA9IDAgfTtcbiAgICBsZXQgcyA6PSAueyAuLnIsIC5rID0gNSB9O1xuICAgIGxldCB0IDo9IC57IC4ucywgLncgPSBXcmFwcGVyKHZhbHVlID0gOSkgfTtcbiAgICBhc3NlcnQoYXBwbHkodCwgc2NhbGUoYnkgPSAyLCB4ID0gMykpID09IDcpO1xuICAgIGxldCBjIDo9IHQudy5jbG9uZSgpO1xuICAgIGFzc2VydChjLnZhbHVlID09IDkpO1xuICAgIGFzc2VydChmaXJzdCgoNCwgXCJzXCIpKSA9PSA0KTtcbiAgICBsZXQgdSA6PSAueyAuLnIsIC5sID0gTG9jYWwobiA9IDMpIH07XG4gICAgYXNzZXJ0KHUubC5kZXNjcmliZSgpID09IDMpO1xuICAgIGFzc2VydChyZWdlbihCb3hlZCh2YWx1ZSA9IDEpLCAueyAuayA9IDIgfSkgPT0gNCk7XG4gICAgbGV0IHcyIDo9IFRhZ2dlZChuID0gMSwgdmFsdWUgPSBcInNcIik7XG4gICAgbGV0IG1vdmVkIDo9IHcyLnZhbHVlO1xuICAgIGxldCBhIDo9IHcyO1xuICAgIGxldCBiIDo9IHcyO1xuICAgIGFzc2VydChhLm4gKyBiLm4gPT0gMik7XG4gICAgYXNzZXJ0KG1vdmVkID09IFwic1wiKTtcbiAgICB2YXIgdzMgOj0gVGFnZ2VkKG4gPSAxLCB2YWx1ZSA9IFwidFwiKTtcbiAgICBsZXQgdGFrZW4gOj0gdzMudmFsdWU7XG4gICAgdzMubiA9IDU7XG4gICAgbGV0IHc0IDo9IHczO1xuICAgIGFzc2VydCh3NC5uICsgdzMubiA9PSAxMCk7XG4gICAgYXNzZXJ0KHRha2VuID09IFwidFwiKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2ludGVncmF0aW9uL3YwXzE2XzBfc3ByZWFkc19kb3R0ZWRfbGFiZWxzX25lZ2F0aXZlX2JvdW5kc19hbmRfY29weV9mbG93cy5tdGwiLCJuYW1lIjoidjBfMTZfMF9zcHJlYWRzX2RvdHRlZF9sYWJlbHNfbmVnYXRpdmVfYm91bmRzX2FuZF9jb3B5X2Zsb3dzLm10bCJ9"></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.generics.row-bounds.legality-2}

A negative row bound is satisfied only when none of its named fields match; it accepts no
trailing `..` and a negative bound in a `where` clause is enforced like an inline one.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0118](../../../../rfcs/4-implemented/rfc-0118-row-bounds.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle">
<summary>Tested by (6)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDEyIiwiY29sIjoiMjAiLCJjb250YWlucyI6Im5lZ2F0aXZlIHJvdyBib3VuZCBgIXsgeiB9YCIsImxpbmUiOiIxMiIsInN0YXR1cyI6InR5cGVjaGVja19lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6Im5lZ19yb3dfYm91bmRfd2hlcmVfY2xhdXNlX3JlamVjdHNfZm9yYmlkZGVuX2ZpZWxkLm10bCIsInNvdXJjZSI6Ii8vIFJGQy0wMTE4IFx1MDBhNzI6IGEgbmVnYXRpdmUgcm93IGJvdW5kIHdyaXR0ZW4gaW4gYSBgd2hlcmVgIGNsYXVzZSBpcyBlbmZvcmNlZFxuLy8gdGhlIHNhbWUgYXMgb25lIHdyaXR0ZW4gaW5saW5lIC0tIGEgcmVjb3JkIGNhcnJ5aW5nIHRoZSBmb3JiaWRkZW4gbGFiZWwgaXNcbi8vIHJlamVjdGVkLCBub3Qgc2lsZW50bHkgYWNjZXB0ZWQgYmVjYXVzZSB0aGUgYm91bmQgbGl2ZXMgaW4gYSBzZXBhcmF0ZVxuLy8gY2xhdXNlIGZyb20gdGhlIHBhcmFtZXRlcidzIG93biBkZWNsYXJhdGlvbi5cbmZ1biBmPHJlY29yZCBUOiAueyAueCwgLnk6IGk2NCwgLi4gfT4odmFsdWU6IFQpIC0+IGk2NFxud2hlcmUgcmVjb3JkIFQ6ICF7IC56IH0ge1xuICAgIHZhbHVlLnlcbn1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IGJhZCA6PSAueyAueCA9IDEsIC55ID0gMiwgLnogPSAzIH07XG4gICAgbGV0IHJlc3VsdCA6PSBmKGJhZCk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL3R5cGVjaGVja2luZy9nZW5lcmljcy9uZWdfcm93X2JvdW5kX3doZXJlX2NsYXVzZV9yZWplY3RzX2ZvcmJpZGRlbl9maWVsZC5tdGwiLCJuYW1lIjoibmVnX3Jvd19ib3VuZF93aGVyZV9jbGF1c2VfcmVqZWN0c19mb3JiaWRkZW5fZmllbGQubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlAwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6Im5lZ2F0aXZlIHJvdyBib3VuZCB0YWtlcyBubyIsImxpbmUiOm51bGwsInN0YXR1cyI6InBhcnNlX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibmVnYXRpdmVfcm93X2JvdW5kX3JlamVjdHNfb3Blbi5tdGwiLCJzb3VyY2UiOiIvLyBOZWdhdGl2ZSAoUkZDLTAxMTggXHUwMGE3Mik6IGEgbmVnYXRpdmUgcm93IGJvdW5kIG5hbWVzIGxhYmVscyB0aGF0IG11c3QgYmUgYWJzZW50LCBzbyB0aGVyZVxuLy8gaXMgbm8gcmVzdCB0byBxdWFudGlmeSBvdmVyIGFuZCBgLi5gIGlzIG1lYW5pbmdsZXNzLiBSZWplY3RlZCByYXRoZXIgdGhhbiBpZ25vcmVkLlxuZnVuIGY8cmVjb3JkIFQ6ICF7IC54LCAuLiB9Pih2OiBUKSAtPiBpNjQgeyAxIH1cblxuZnVuIG1haW4oKSB7IH1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvcGFyc2luZy9uZWdhdGl2ZV9yb3dfYm91bmRfcmVqZWN0c19vcGVuLm10bCIsIm5hbWUiOiJuZWdhdGl2ZV9yb3dfYm91bmRfcmVqZWN0c19vcGVuLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJlY29yZF9ib3VuZF9pbmxpbmVfYW5kX3doZXJlX2NsYXVzZV9jb21iaW5lZC5tdGwiLCJzb3VyY2UiOiIvLyBSRkMtMDExOCBcdTAwYTcxOiB0aGUgYHJlY29yZGAgbWFya2VyIGFuZCBhIHJvdyBib3VuZCBtYXkgYmUgd3JpdHRlbiBhdCB0aGVcbi8vIGdlbmVyaWMgcGFyYW1ldGVyJ3Mgb3duIGRlY2xhcmF0aW9uIEFORCBzZXBhcmF0ZWx5IGluIGEgYHdoZXJlYCBjbGF1c2UgZm9yXG4vLyB0aGUgc2FtZSBwYXJhbWV0ZXI7IHRoZSB0d28gcG9zaXRpb25zIGNvbXBvc2UuIEFsc28gZXhlcmNpc2VzIFx1MDBhNzJhIChhIGJvdW5kXG4vLyBmaWVsZCwgYHhgLCBtYXkgb21pdCBpdHMgdHlwZSkgYW5kIFx1MDBhNzIgKGEgbmVnYXRpdmUgd2hlcmUtY2xhdXNlIGJvdW5kIGlzXG4vLyBlbmZvcmNlZCwgbm90IGp1c3QgcGFyc2VkKS5cbmZ1biBmPHJlY29yZCBUOiAueyAueCwgLnk6IGk2NCwgLi4gfT4odmFsdWU6IFQpIC0+IGk2NFxud2hlcmUgcmVjb3JkIFQ6ICF7IC56IH0ge1xuICAgIHZhbHVlLnlcbn1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IG9rIDo9IC57IC54ID0gXCJoaVwiLCAueSA9IDUgfTtcbiAgICBsZXQgcmVzdWx0IDo9IGYob2spO1xuICAgIGFzc2VydChyZXN1bHQgPT0gNSk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL3R5cGVjaGVja2luZy9nZW5lcmljcy9yZWNvcmRfYm91bmRfaW5saW5lX2FuZF93aGVyZV9jbGF1c2VfY29tYmluZWQubXRsIiwibmFtZSI6InJlY29yZF9ib3VuZF9pbmxpbmVfYW5kX3doZXJlX2NsYXVzZV9jb21iaW5lZC5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InNwcmVhZF9sYWJlbF9hYnNlbnRfYnlfdW50eXBlZF9uZWdhdGl2ZV9ib3VuZC5tdGwiLCJzb3VyY2UiOiIvLyBtZXRlbC1jb3JlIzE0NTY6IG9ubHkgYSBsYWJlbC1vbmx5IGV4Y2x1c2lvbiBwcm92ZXMgYSBsYWJlbCBhYnNlbnQsIHNvIG9ubHkgaXQgYWxsb3dzIGEgc3ByZWFkXG4vLyB0aGF0IHdyaXRlcyB0aGF0IGxhYmVsLiBBIHR5cGVkIGV4Y2x1c2lvbiBzdGlsbCB3b3JrcyBhcyB0aGUgYm91bmQgaXQgaXMuXG5mdW4gYWRkX2lubGluZTxyZWNvcmQgUjogIXsgLnRva2VuIH0+KGQ6IC57IC4uUiB9KSAtPiAueyAudG9rZW46IFN0cmluZywgLi5SIH0ge1xuICAgIC57IC50b2tlbiA9IFwic2VjcmV0XCIudG9fc3RyaW5nKCksIC4uZCB9XG59XG5cbmZ1biBhZGRfd2hlcmU8cmVjb3JkIFI+KGQ6IC57IC4uUiB9KSAtPiAueyAudG9rZW46IFN0cmluZywgLi5SIH0gd2hlcmUgUjogIXsgLnRva2VuIH0ge1xuICAgIC57IC50b2tlbiA9IFwic2VjcmV0XCIudG9fc3RyaW5nKCksIC4uZCB9XG59XG5cbmZ1biBhZGRfYm90aDxyZWNvcmQgUjogIXsgLnRva2VuIH0gKyAheyAudG9rZW46IFN0cmluZyB9PihkOiAueyAuLlIgfSkgLT4gLnsgLnRva2VuOiBTdHJpbmcsIC4uUiB9IHtcbiAgICAueyAudG9rZW4gPSBcInNlY3JldFwiLnRvX3N0cmluZygpLCAuLmQgfVxufVxuXG4vLyBBIHR5cGVkIGV4Y2x1c2lvbiBjb25zdHJhaW5zIGNhbGxlcnMgYnkgdHlwZSBvbmx5OiBhIGB0b2tlbjogaTY0YCBzdGlsbCBzYXRpc2ZpZXMgaXQuXG5mdW4gdHlwZWRfb25seTxyZWNvcmQgUjogIXsgLnRva2VuOiBTdHJpbmcgfT4oZDogLnsgLi5SIH0pIC0+IGk2NCB7IDEgfVxuXG5mdW4gbWFpbigpIHtcbiAgICBhc3NlcnQoYWRkX2lubGluZSgueyAudXNlciA9IDMgfSkudG9rZW4gPT0gXCJzZWNyZXRcIik7XG4gICAgYXNzZXJ0KGFkZF93aGVyZSgueyAudXNlciA9IDQgfSkudXNlciA9PSA0KTtcbiAgICBhc3NlcnQoYWRkX2JvdGgoLnsgLnVzZXIgPSA1IH0pLnRva2VuID09IFwic2VjcmV0XCIpO1xuICAgIGFzc2VydCh0eXBlZF9vbmx5KC57IC50b2tlbiA9IDUgfSkgPT0gMSk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9yZWNvcmRzL3NwcmVhZF9sYWJlbF9hYnNlbnRfYnlfdW50eXBlZF9uZWdhdGl2ZV9ib3VuZC5tdGwiLCJuYW1lIjoic3ByZWFkX2xhYmVsX2Fic2VudF9ieV91bnR5cGVkX25lZ2F0aXZlX2JvdW5kLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDEyIiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCBwcm92ZSBmaWVsZCBgdG9rZW5gIGFic2VudCBmcm9tIHRoZSBzcHJlYWQgcm93IiwibGluZSI6IjUiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJzcHJlYWRfdHlwZWRfbmVnYXRpdmVfYm91bmRfaXNfbm90X2Fic2VuY2UubXRsIiwic291cmNlIjoiLy8gbWV0ZWwtY29yZSMxNDU2OiBgIXsgdG9rZW46IFN0cmluZyB9YCBvbmx5IHJ1bGVzIG91dCBhIGBTdHJpbmdgIGB0b2tlbmA7IHRoZSByb3cgbWF5IHN0aWxsIGhvbGRcbi8vIGB0b2tlbmAgYXQgYW5vdGhlciB0eXBlLCBzbyBpdCBpcyBub3QgYW4gYWJzZW50LWxhYmVsIGZhY3QgYW5kIGEgc3ByZWFkIGNhbm5vdCByZWx5IG9uIGl0XG4vLyAoc3BlYy50eXBlcy5nZW5lcmljcy5vcGVuLXJvd3MubGVnYWxpdHktNCkuXG5mdW4gYWRkX3Rva2VuPHJlY29yZCBSOiAheyAudG9rZW46IFN0cmluZyB9PihkOiAueyAuLlIgfSkgLT4gLnsgLnRva2VuOiBTdHJpbmcsIC4uUiB9IHtcbiAgICAueyAudG9rZW4gPSBcInNlY3JldFwiLnRvX3N0cmluZygpLCAuLmQgfSAvLyBFUlJPUltUMDAxMl1cbn1cblxuZnVuIG1haW4oKSB7fVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvcmVjb3Jkcy9zcHJlYWRfdHlwZWRfbmVnYXRpdmVfYm91bmRfaXNfbm90X2Fic2VuY2UubXRsIiwibmFtZSI6InNwcmVhZF90eXBlZF9uZWdhdGl2ZV9ib3VuZF9pc19ub3RfYWJzZW5jZS5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDEyIiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCBwcm92ZSBmaWVsZCBgdG9rZW5gIGFic2VudCBmcm9tIHRoZSBzcHJlYWQgcm93IiwibGluZSI6IjMiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJzcHJlYWRfdHlwZWRfbmVnYXRpdmVfd2hlcmVfYm91bmRfaXNfbm90X2Fic2VuY2UubXRsIiwic291cmNlIjoiLy8gVGhlIHNhbWUgcnVsZSBmb3IgYSBuZWdhdGl2ZSBib3VuZCB3cml0dGVuIGluIGEgYHdoZXJlYCBjbGF1c2UuXG5mdW4gYWRkX3Rva2VuPHJlY29yZCBSPihkOiAueyAuLlIgfSkgLT4gLnsgLnRva2VuOiBTdHJpbmcsIC4uUiB9IHdoZXJlIFI6ICF7IC50b2tlbjogU3RyaW5nIH0ge1xuICAgIC57IC50b2tlbiA9IFwic2VjcmV0XCIudG9fc3RyaW5nKCksIC4uZCB9IC8vIEVSUk9SW1QwMDEyXVxufVxuXG5mdW4gbWFpbigpIHt9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL3R5cGVjaGVja2luZy9yZWNvcmRzL3NwcmVhZF90eXBlZF9uZWdhdGl2ZV93aGVyZV9ib3VuZF9pc19ub3RfYWJzZW5jZS5tdGwiLCJuYW1lIjoic3ByZWFkX3R5cGVkX25lZ2F0aXZlX3doZXJlX2JvdW5kX2lzX25vdF9hYnNlbmNlLm10bCJ9"></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.generics.row-bounds.legality-3}

A field in a row bound may omit its type, constraining the field label while accepting any
field type.

<!-- rfc.py:last_reviewed 7aae970193f94e38bc185aef533ec5db127b3c47 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0118](../../../../rfcs/4-implemented/rfc-0118-row-bounds.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (2)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6IjkzX3Jvd19ib3VuZHMubXRsIiwic291cmNlIjoiZnVuIGNsb3NlZF9vazxyZWNvcmQgVDogLnsgLng6IGk2NCwgLnk6IGk2NCB9PihfdmFsdWU6IFQpIC0+IGk2NCB7IDEgfVxuXG5mdW4gb3Blbl9vazxyZWNvcmQgVDogLnsgLng6IGk2NCwgLi4gfT4oX3ZhbHVlOiBUKSAtPiBpNjQgeyAyIH1cblxuZnVuIGxhYmVsX29ubHlfb2s8cmVjb3JkIFQ6IC57IC50b2tlbiB9PihfdmFsdWU6IFQpIC0+IGk2NCB7IDMgfVxuXG5mdW4gbWl4ZWRfb2s8cmVjb3JkIFQ6IC57IC50b2tlbiwgLnk6IGk2NCwgLi4gfT4oX3ZhbHVlOiBUKSAtPiBpNjQgeyA0IH1cblxuZnVuIHdoZXJlX21hcmtlcl9vazxUPihfdmFsdWU6IFQpIC0+IGk2NFxud2hlcmUgcmVjb3JkIFQ6IC57IC54OiBpNjQsIC4uIH0ge1xuICAgIDVcbn1cblxuZnVuIGFueV9yZWNvcmQ8cmVjb3JkIFQ+KF92YWx1ZTogVCkgLT4gaTY0IHsgNiB9XG5cbmZ1biBuZWdfdHlwZWRfb2s8cmVjb3JkIFQ6ICF7IC54OiBmNjQgfT4oX3ZhbHVlOiBUKSAtPiBpNjQgeyA3IH1cblxuZnVuIG5lZ19sYWJlbF9vazxyZWNvcmQgVDogIXsgLnogfT4oX3ZhbHVlOiBUKSAtPiBpNjQgeyA4IH1cblxuZnVuIG1haW4oKSB7XG4gICAgYXNzZXJ0KGNsb3NlZF9vaygueyAueCA9IDEsIC55ID0gMiB9KSA9PSAxKTtcbiAgICBhc3NlcnQob3Blbl9vaygueyAueCA9IDEsIC55ID0gMiwgLmV4dHJhID0gMyB9KSA9PSAyKTtcbiAgICBhc3NlcnQobGFiZWxfb25seV9vaygueyAudG9rZW4gPSBcImlkXCIgfSkgPT0gMyk7XG4gICAgYXNzZXJ0KG1peGVkX29rKC57IC50b2tlbiA9IHRydWUsIC55ID0gOSwgLmV4dHJhID0gMSB9KSA9PSA0KTtcbiAgICBhc3NlcnQod2hlcmVfbWFya2VyX29rKC57IC54ID0gMSwgLmV4dHJhID0gMiB9KSA9PSA1KTtcbiAgICBhc3NlcnQoYW55X3JlY29yZCgueyAuYW55dGhpbmcgPSAxIH0pID09IDYpO1xuICAgIGFzc2VydChuZWdfdHlwZWRfb2soLnsgLnggPSAxIH0pID09IDcpO1xuICAgIGFzc2VydChuZWdfbGFiZWxfb2soLnsgLnggPSAxIH0pID09IDgpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3Ivc3RydWN0cy85M19yb3dfYm91bmRzLm10bCIsIm5hbWUiOiI5M19yb3dfYm91bmRzLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJlY29yZF9ib3VuZF9pbmxpbmVfYW5kX3doZXJlX2NsYXVzZV9jb21iaW5lZC5tdGwiLCJzb3VyY2UiOiIvLyBSRkMtMDExOCBcdTAwYTcxOiB0aGUgYHJlY29yZGAgbWFya2VyIGFuZCBhIHJvdyBib3VuZCBtYXkgYmUgd3JpdHRlbiBhdCB0aGVcbi8vIGdlbmVyaWMgcGFyYW1ldGVyJ3Mgb3duIGRlY2xhcmF0aW9uIEFORCBzZXBhcmF0ZWx5IGluIGEgYHdoZXJlYCBjbGF1c2UgZm9yXG4vLyB0aGUgc2FtZSBwYXJhbWV0ZXI7IHRoZSB0d28gcG9zaXRpb25zIGNvbXBvc2UuIEFsc28gZXhlcmNpc2VzIFx1MDBhNzJhIChhIGJvdW5kXG4vLyBmaWVsZCwgYHhgLCBtYXkgb21pdCBpdHMgdHlwZSkgYW5kIFx1MDBhNzIgKGEgbmVnYXRpdmUgd2hlcmUtY2xhdXNlIGJvdW5kIGlzXG4vLyBlbmZvcmNlZCwgbm90IGp1c3QgcGFyc2VkKS5cbmZ1biBmPHJlY29yZCBUOiAueyAueCwgLnk6IGk2NCwgLi4gfT4odmFsdWU6IFQpIC0+IGk2NFxud2hlcmUgcmVjb3JkIFQ6ICF7IC56IH0ge1xuICAgIHZhbHVlLnlcbn1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IG9rIDo9IC57IC54ID0gXCJoaVwiLCAueSA9IDUgfTtcbiAgICBsZXQgcmVzdWx0IDo9IGYob2spO1xuICAgIGFzc2VydChyZXN1bHQgPT0gNSk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL3R5cGVjaGVja2luZy9nZW5lcmljcy9yZWNvcmRfYm91bmRfaW5saW5lX2FuZF93aGVyZV9jbGF1c2VfY29tYmluZWQubXRsIiwibmFtZSI6InJlY29yZF9ib3VuZF9pbmxpbmVfYW5kX3doZXJlX2NsYXVzZV9jb21iaW5lZC5tdGwifQ=="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.generics.row-bounds.legality-4}

A row bound is checked against the argument type's interface row: its public fields, the
same in every module, including the type's own. A struct with matching public fields satisfies
it; a private field never contributes, and an exact bound constrains only the public row. For a
residual or named view, the interface row is its present fields that are public in its brand.
An enum's row is empty.

> **Pending** metel-core#2138 the implementation accepts only records for a row bound.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0118](../../../../rfcs/4-implemented/rfc-0118-row-bounds.md), [rfc-0243](../../../../rfcs/3-integrated/rfc-0243-row-visibility-follows-field-visibility-retiring-the-named-record-kind.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (2)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDEyIiwiY29sIjpudWxsLCJjb250YWlucyI6InN0cnVjdCBuZXZlciBzYXRpc2ZpZXMgYSByb3cgYm91bmQiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJuZWdfNDRfZnVsbF93aWR0aF9wcm9qZWN0aW9uX3N0aWxsX3JlamVjdGVkX2J5X3Jvd19ib3VuZC5tdGwiLCJzb3VyY2UiOiIvLyBSZWdyZXNzaW9uIChtZXRlbC1jb3JlIzg1NywgUkZDLTAxMzcgc2xpY2UgMSdzIG93biBub3JtYWxpemF0aW9uIHJ1bGUsIGFuZFxuLy8gUkZDLTAxMzcgc2VjMydzIHdvcmtlZCBleGFtcGxlKTogYSBwcm9qZWN0aW9uIG5hbWluZyBldmVyeSBmaWVsZCBhIHN0cnVjdFxuLy8gZGVjbGFyZXMgbm9ybWFsaXplcyBiYWNrIHRvIHRoZSBwbGFpbiBzdHJ1Y3QgdHlwZSByYXRoZXIgdGhhbiBzdGF5aW5nIGFcbi8vIGRpc3RpbmN0IGJyYW5kZWQgcmVzaWR1YWwuIENvbmZpcm1zIHRoZSBub3JtYWxpemF0aW9uIGRvZXNuJ3QgYWNjaWRlbnRhbGx5XG4vLyBlYXJuIHJvdy1ib3VuZCBlbGlnaWJpbGl0eSAtLSBoLnsgZmQsIG5hbWUgfSwgZnVsbCB3aWR0aCwgaXMgcmVqZWN0ZWQgYnkgYSByb3dcbi8vIGJvdW5kIHRoZSBleGFjdCBzYW1lIHdheSBhIGJhcmUgYEhhbmRsZWAgdmFsdWUgYWxyZWFkeSBpcy5cblxuc3RydWN0IEhhbmRsZSB7IGZkOiBpNjQsIG5hbWU6IFN0cmluZyB9XG5cbmZ1biB3YW50c19hX3JlY29yZDxyZWNvcmQgVDogLnsgLmZkOiBpNjQsIC5uYW1lOiBTdHJpbmcsIC4uIH0+KHQ6IFQpIC0+IGk2NCB7IHQuZmQgfVxuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgaCA6PSBIYW5kbGUoZmQgPSAzLCBuYW1lID0gXCJ4XCIpO1xuICAgIGxldCBfIDo9IHdhbnRzX2FfcmVjb3JkKGgueyAuZmQsIC5uYW1lIH0pO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvc3RydWN0cy9uZWdfNDRfZnVsbF93aWR0aF9wcm9qZWN0aW9uX3N0aWxsX3JlamVjdGVkX2J5X3Jvd19ib3VuZC5tdGwiLCJuYW1lIjoibmVnXzQ0X2Z1bGxfd2lkdGhfcHJvamVjdGlvbl9zdGlsbF9yZWplY3RlZF9ieV9yb3dfYm91bmQubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDEyIiwiY29sIjpudWxsLCJjb250YWlucyI6InN0cnVjdCBuZXZlciBzYXRpc2ZpZXMgYSByb3cgYm91bmQiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJzdGFnZTVfbmVnXzI2X3Jvd19ib3VuZF9zdHJ1Y3RfcmVqZWN0ZWQubXRsIiwic291cmNlIjoic3RydWN0IFBvaW50IHtcbiAgICB4OiBpNjQsXG59XG5cbmZ1biBuZWVkX3JlY29yZDxyZWNvcmQgVDogLnsgLng6IGk2NCwgLi4gfT4oX3ZhbHVlOiBUKSAtPiBpNjQgeyAwIH1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IF8gOj0gbmVlZF9yZWNvcmQoUG9pbnQoeCA9IDEpKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL3N0cnVjdHMvc3RhZ2U1X25lZ18yNl9yb3dfYm91bmRfc3RydWN0X3JlamVjdGVkLm10bCIsIm5hbWUiOiJzdGFnZTVfbmVnXzI2X3Jvd19ib3VuZF9zdHJ1Y3RfcmVqZWN0ZWQubXRsIn0="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.generics.row-bounds.legality-5}

Brace syntax after a parameter or `let` annotation denotes an exact record type, while the
same syntax in a generic parameter or `where` constraint denotes a row bound.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0118](../../../../rfcs/4-implemented/rfc-0118-row-bounds.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Ijk1X3JlY29yZF90eXBlX3ZzX3Jvd19ib3VuZF9ieV9wb3NpdGlvbi5tdGwiLCJzb3VyY2UiOiIvLyBSRkMtMDExOCBcdTAwYTc0OiB0aGUgc2FtZSBgeyAuLi4gfWAgYnJhY2Ugc3ludGF4IG1lYW5zIGFuIFJGQy0wMTE2IGNsb3NlZCByZWNvcmQgdHlwZVxuLy8gYWZ0ZXIgYDpgIGluIGEgcGFyYW0vbGV0IGFubm90YXRpb24sIGFuZCBhIHJvdyBib3VuZCBhZnRlciBgOmAgaW4gYSBnZW5lcmljX3BhcmFtIG9yXG4vLyB3aGVyZV9jb25zdHJhaW50IC0tIGRpc3Rpbmd1aXNoZWQgYnkgcG9zaXRpb24gYWxvbmUsIGJvdGggaW4gb25lIHByb2dyYW0uXG5cbmZ1biB0YWtlc19yZWNvcmQocDogLnsgLng6IGk2NCwgLnk6IGk2NCB9KSAtPiBpNjQge1xuICAgIHAueCArIHAueVxufVxuXG5mdW4gdGFrZXNfcm93X2JvdW5kPHJlY29yZCBUOiAueyAueDogaTY0LCAuLiB9Pih2OiBUKSAtPiBpNjQge1xuICAgIHYueFxufVxuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgciA6PSAueyAueCA9IDEsIC55ID0gMiB9O1xuICAgIGFzc2VydCh0YWtlc19yZWNvcmQocikgPT0gMyk7XG5cbiAgICBsZXQgd2lkZXIgOj0gLnsgLnggPSA1LCAueSA9IDYsIC56ID0gNyB9O1xuICAgIGFzc2VydCh0YWtlc19yb3dfYm91bmQod2lkZXIpID09IDUpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3Ivc3RydWN0cy85NV9yZWNvcmRfdHlwZV92c19yb3dfYm91bmRfYnlfcG9zaXRpb24ubXRsIiwibmFtZSI6Ijk1X3JlY29yZF90eXBlX3ZzX3Jvd19ib3VuZF9ieV9wb3NpdGlvbi5tdGwifQ=="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.generics.row-bounds.legality-6}

A field a row bound lists is accessible via field access (`p.x`) from inside the function
body, for reading only ([legality-11](#spec.types.generics.row-bounds.legality-11)); a field the
bound doesn't list is not, even when a caller's concrete argument happens to carry it.

<!-- rfc.py:last_reviewed 7aae970193f94e38bc185aef533ec5db127b3c47 -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Ijk0X3Jvd19ib3VuZF9maWVsZF9hY2Nlc3MubXRsIiwic291cmNlIjoiLy8gIzY0NTogZG90LWFjY2VzcyB0byBhIGZpZWxkIGV4cGxpY2l0bHkgbmFtZWQgaW4gYSByb3cgYm91bmQsIHRocm91Z2ggYW4gYWJzdHJhY3QsXG4vLyByb3ctYm91bmRlZCBnZW5lcmljIHR5cGUgcGFyYW1ldGVyIFx1MjAxNCBib3RoIGNsb3NlZCBhbmQgb3BlbiBib3VuZHMsIHR5cGVkIGFuZCB1bnR5cGVkXG4vLyBmaWVsZCBmb3JtcywgYW5kIHdyaXRpbmcgdGhyb3VnaCBhIG11dGFibGUgcmVmZXJlbmNlLlxuXG5mdW4gZ2V0X3g8cmVjb3JkIFQ6IC57IC54OiBmNjQgfT4ocDogVCkgLT4gZjY0IHtcbiAgICBwLnhcbn1cblxuZnVuIHNxdWFyZWRfbWFnbml0dWRlPHJlY29yZCBUOiAueyAueDogZjY0LCAueTogZjY0LCAuLiB9PihwOiBUKSAtPiBmNjQge1xuICAgIHAueCAqIHAueCArIHAueSAqIHAueVxufVxuXG5mdW4gZ2V0X25hbWU8cmVjb3JkIFQ6IC57IC5uYW1lLCAuLiB9PihwOiBUKSAtPiBpNjQge1xuICAgIHAubmFtZVxufVxuXG5mdW4gYnVtcDxyZWNvcmQgVDogLnsgLmNvdW50OiBpNjQsIC4uIH0+KHA6ICZ2YXIgVCkge1xuICAgIHAuY291bnQgKz0gMTtcbn1cblxuZnVuIG1haW4oKSB7XG4gICAgYXNzZXJ0KGdldF94KC57IC54ID0gMy4wIH0pID09IDMuMCk7XG4gICAgYXNzZXJ0KHNxdWFyZWRfbWFnbml0dWRlKC57IC54ID0gMy4wLCAueSA9IDQuMCB9KSA9PSAyNS4wKTtcbiAgICBhc3NlcnQoc3F1YXJlZF9tYWduaXR1ZGUoLnsgLnggPSAzLjAsIC55ID0gNC4wLCAuZXh0cmEgPSBcImlnbm9yZWRcIiB9KSA9PSAyNS4wKTtcbiAgICBhc3NlcnQoZ2V0X25hbWUoLnsgLm5hbWUgPSA0MiwgLm90aGVyID0gXCJoaVwiIH0pID09IDQyKTtcblxuICAgIHZhciByIDo9IC57IC5jb3VudCA9IDEgfTtcbiAgICBidW1wKCZ2YXIgcik7XG4gICAgYXNzZXJ0KHIuY291bnQgPT0gMik7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9zdHJ1Y3RzLzk0X3Jvd19ib3VuZF9maWVsZF9hY2Nlc3MubXRsIiwibmFtZSI6Ijk0X3Jvd19ib3VuZF9maWVsZF9hY2Nlc3MubXRsIn0="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.generics.row-bounds.legality-7}

A record pattern against a value whose type is a type parameter treats the value as a place: it
must end in `..`, even under a closed bound, since an exact public row says nothing about
private fields; it binds by copy or shared borrow; and it neither consumes nor discards the
value. Naming a field the bound doesn't list is rejected regardless of `..`.

> **Pending** metel-core#2224 the implementation accepts a closed-bound pattern without `..` and discards the rest.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle">
<summary>Tested by (4)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Ijk2X3Jvd19ib3VuZF9yZXN0X3BhdHRlcm4ubXRsIiwic291cmNlIjoiLy8gIzY0NjogYSByZWNvcmQgcGF0dGVybidzIHRyYWlsaW5nIGAuLmAgcmVhZHMgYSByb3ctYm91bmRlZCB0eXBlIHBhcmFtZXRlcidzIGxpc3RlZFxuLy8gZmllbGRzIGFuZCBkaXNjYXJkcyB0aGUgcmVzdCAtLSByZXF1aXJlZCBmb3IgYW4gb3BlbiBib3VuZCAod2hvc2UgZnVsbCBmaWVsZCBzZXQgaXNuJ3Rcbi8vIGtub3duIGhlcmUpLCBvcHRpb25hbCBzdWdhciBmb3IgYSBjbG9zZWQgYm91bmQgKHdob3NlIGZpZWxkcyBhcmUgYWxyZWFkeSBleGhhdXN0aXZlbHlcbi8vIGxpc3RlZCBieSB0aGUgYm91bmQgaXRzZWxmKS5cblxuZnVuIGRlc2NyaWJlPHJlY29yZCBUOiAueyAueDogZjY0LCAuLiB9PihwOiBUKSAtPiBmNjQge1xuICAgIG1hdGNoIChwKSB7XG4gICAgICAgIC57IC54LCAuLiB9ID0+IHgsXG4gICAgfVxufVxuXG5mdW4gZ2V0X3hfY2xvc2VkPHJlY29yZCBUOiAueyAueDogZjY0IH0+KHA6IFQpIC0+IGY2NCB7XG4gICAgbWF0Y2ggKHApIHtcbiAgICAgICAgLnsgLngsIC4uIH0gPT4geCxcbiAgICB9XG59XG5cbmZ1biBnZXRfeF9jbG9zZWRfbm9fcmVzdDxyZWNvcmQgVDogLnsgLng6IGY2NCwgLnk6IGY2NCB9PihwOiBUKSAtPiBmNjQge1xuICAgIG1hdGNoIChwKSB7XG4gICAgICAgIC57IC54LCAueSB9ID0+IHggKyB5LFxuICAgIH1cbn1cblxuZnVuIG1haW4oKSB7XG4gICAgYXNzZXJ0KGRlc2NyaWJlKC57IC54ID0gMy4wIH0pID09IDMuMCk7XG4gICAgYXNzZXJ0KGRlc2NyaWJlKC57IC54ID0gMy4wLCAueSA9IDQuMCwgLmxhYmVsID0gXCJpZ25vcmVkXCIgfSkgPT0gMy4wKTtcbiAgICBhc3NlcnQoZ2V0X3hfY2xvc2VkKC57IC54ID0gNS4wIH0pID09IDUuMCk7XG4gICAgYXNzZXJ0KGdldF94X2Nsb3NlZF9ub19yZXN0KC57IC54ID0gMS4wLCAueSA9IDIuMCB9KSA9PSAzLjApO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3Ivc3RydWN0cy85Nl9yb3dfYm91bmRfcmVzdF9wYXR0ZXJuLm10bCIsIm5hbWUiOiI5Nl9yb3dfYm91bmRfcmVzdF9wYXR0ZXJuLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjYiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJyb3dfYm91bmRfcGF0dGVybl9taXNzaW5nX2ZpZWxkX3dpdGhvdXRfcmVzdF9pc190MDAwMS5tdGwiLCJzb3VyY2UiOiIvLyAjNjQ2OiBhIGNsb3NlZCByb3cgYm91bmQncyBmaWVsZHMgYXJlIGZ1bGx5IGtub3duLCBidXQgYSByZWNvcmQgcGF0dGVybiB3aXRob3V0IGAuLmBcbi8vIG11c3Qgc3RpbGwgbmFtZSBldmVyeSBvbmUgb2YgdGhlbSAtLSB0aGUgc2FtZSBjb21wbGV0ZW5lc3MgcnVsZSBhbiBhbm9ueW1vdXMgcmVjb3JkIG9yXG4vLyBuYW1lZCBzdHJ1Y3QgcGF0dGVybiBhbHJlYWR5IGVuZm9yY2VzLlxuZnVuIGdldF94PHJlY29yZCBUOiAueyAueDogZjY0LCAueTogZjY0IH0+KHA6IFQpIC0+IGY2NCB7XG4gICAgbWF0Y2ggKHApIHtcbiAgICAgICAgLnsgLnggfSA9PiB4LFxuICAgIH1cbn1cblxuZnVuIG1haW4oKSB7XG4gICAgcHJpbnRsbihnZXRfeCgueyAueCA9IDEuMCwgLnkgPSAyLjAgfSkpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvZ2VuZXJpY3Mvcm93X2JvdW5kX3BhdHRlcm5fbWlzc2luZ19maWVsZF93aXRob3V0X3Jlc3RfaXNfdDAwMDEubXRsIiwibmFtZSI6InJvd19ib3VuZF9wYXR0ZXJuX21pc3NpbmdfZmllbGRfd2l0aG91dF9yZXN0X2lzX3QwMDAxLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAzIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjUiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJyb3dfYm91bmRfcGF0dGVybl9uYW1lc19maWVsZF9vdXRzaWRlX2JvdW5kX2lzX3QwMDAzLm10bCIsInNvdXJjZSI6Ii8vICM2NDY6IGAuLmAgZGlzY2FyZHMgZmllbGRzIHRoZSBwYXR0ZXJuIGRvZXNuJ3QgbmFtZSAtLSBpdCBkb2Vzbid0IGxldCB0aGUgcGF0dGVybiBuYW1lXG4vLyBhIGZpZWxkIHRoZSBib3VuZCBuZXZlciBwcm9taXNlZCBpcyB0aGVyZSwgZXZlbiBvbmUgYSBwYXJ0aWN1bGFyIGNhbGxlciBoYXBwZW5zIHRvIHBhc3MuXG5mdW4gZGVzY3JpYmU8cmVjb3JkIFQ6IC57IC54OiBmNjQsIC4uIH0+KHA6IFQpIC0+IGY2NCB7XG4gICAgbWF0Y2ggKHApIHtcbiAgICAgICAgLnsgLngsIC56LCAuLiB9ID0+IHggKyB6LFxuICAgIH1cbn1cblxuZnVuIG1haW4oKSB7XG4gICAgcHJpbnRsbihkZXNjcmliZSgueyAueCA9IDEuMCwgLnogPSAyLjAgfSkpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvZ2VuZXJpY3Mvcm93X2JvdW5kX3BhdHRlcm5fbmFtZXNfZmllbGRfb3V0c2lkZV9ib3VuZF9pc190MDAwMy5tdGwiLCJuYW1lIjoicm93X2JvdW5kX3BhdHRlcm5fbmFtZXNfZmllbGRfb3V0c2lkZV9ib3VuZF9pc190MDAwMy5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjUiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJyb3dfYm91bmRfcGF0dGVybl93aXRob3V0X3Jlc3Rfb25fb3Blbl9ib3VuZF9pc190MDAwMS5tdGwiLCJzb3VyY2UiOiIvLyAjNjQ2OiBhbiBvcGVuIHJvdyBib3VuZCdzIGZ1bGwgZmllbGQgc2V0IGlzbid0IGtub3duIGhlcmUsIHNvIGEgcmVjb3JkIHBhdHRlcm4gdGhhdFxuLy8gZG9lc24ndCBlbmQgaW4gYC4uYCBjYW4gbmV2ZXIgYmUgZXhoYXVzdGl2ZSBhZ2FpbnN0IGl0LlxuZnVuIGRlc2NyaWJlPHJlY29yZCBUOiAueyAueDogZjY0LCAuLiB9PihwOiBUKSAtPiBmNjQge1xuICAgIG1hdGNoIChwKSB7XG4gICAgICAgIC57IC54IH0gPT4geCxcbiAgICB9XG59XG5cbmZ1biBtYWluKCkge1xuICAgIHByaW50bG4oZGVzY3JpYmUoLnsgLnggPSAxLjAgfSkpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvZ2VuZXJpY3Mvcm93X2JvdW5kX3BhdHRlcm5fd2l0aG91dF9yZXN0X29uX29wZW5fYm91bmRfaXNfdDAwMDEubXRsIiwibmFtZSI6InJvd19ib3VuZF9wYXR0ZXJuX3dpdGhvdXRfcmVzdF9vbl9vcGVuX2JvdW5kX2lzX3QwMDAxLm10bCJ9"></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.generics.row-bounds.legality-8}

A row bound is a list of entries, optionally followed by `..`. An entry is `.x` (a field `.x` of any type), `.x: T` (a field `.x` of type `T`), `!.x` (no field
`.x`) or `!.x: T` (no field `.x` of type `T`), and the bound holds when every entry holds. The whole-row form `!{ .a, .b: T }` is sugar for
`{ !.a, !.b: T, .. }`, and `.{ .. }` alone is not a bound.

<!-- rfc.py:last_reviewed 6fecc8dcbfdd36500a77b2f6139e5f5ef970ce10 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0189](../../../../rfcs/4-implemented/rfc-0189-per-label-negative-row-bounds.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle">
<summary>Tested by (7)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDQzIiwiY29sIjpudWxsLCJjb250YWlucyI6ImNsb3NlZCByb3cgYm91bmQgaGFzIGEgbmVnYXRpdmUgZW50cnkiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJuZWdfYV9uZWdhdGl2ZV9lbnRyeV9pbl9hX2Nsb3NlZF9yb3dfaXNfdDAwNDMubXRsIiwic291cmNlIjoiZnVuIGY8cmVjb3JkIFI6IC57IC54OiBmNjQsICEudG9rZW4gfT4ocjogUikge31cblxuZnVuIG1haW4oKSB7fVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvZ2VuZXJpY3MvbmVnX2FfbmVnYXRpdmVfZW50cnlfaW5fYV9jbG9zZWRfcm93X2lzX3QwMDQzLm10bCIsIm5hbWUiOiJuZWdfYV9uZWdhdGl2ZV9lbnRyeV9pbl9hX2Nsb3NlZF9yb3dfaXNfdDAwNDMubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDEyIiwiY29sIjpudWxsLCJjb250YWlucyI6Im5vdCBzYXRpc2ZpZWQgYmVjYXVzZSB0aGUgcmVjb3JkIGhhcyBsYWJlbCBgdG9rZW5gIiwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibmVnX2FfcmVjb3JkX3dpdGhfYV9mb3JiaWRkZW5fbGFiZWxfZG9lc19ub3Rfc2F0aXNmeV9hX25lZ2F0aXZlX2VudHJ5Lm10bCIsInNvdXJjZSI6ImZ1biBmPHJlY29yZCBSOiAueyAueCwgIS50b2tlbiwgLi4gfT4ocjogUikgLT4gaTY0IHsgMSB9XG5cbmZ1biBtYWluKCkge1xuICAgIGxldCBhIDo9IGYoLnsgLnggPSAxLCAudG9rZW4gPSAyIH0pO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvZ2VuZXJpY3MvbmVnX2FfcmVjb3JkX3dpdGhfYV9mb3JiaWRkZW5fbGFiZWxfZG9lc19ub3Rfc2F0aXNmeV9hX25lZ2F0aXZlX2VudHJ5Lm10bCIsIm5hbWUiOiJuZWdfYV9yZWNvcmRfd2l0aF9hX2ZvcmJpZGRlbl9sYWJlbF9kb2VzX25vdF9zYXRpc2Z5X2FfbmVnYXRpdmVfZW50cnkubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDQzIiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCBhbGwgaG9sZCIsImxpbmUiOm51bGwsInN0YXR1cyI6InR5cGVjaGVja19lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6Im5lZ19jb250cmFkaWN0b3J5X2VudHJpZXNfZm9yX29uZV9sYWJlbF9hcmVfdDAwNDMubXRsIiwic291cmNlIjoiZnVuIGY8cmVjb3JkIFI6IC57IC54LCAhLngsIC4uIH0+KHI6IFIpIHt9XG5cbmZ1biBtYWluKCkge31cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL2dlbmVyaWNzL25lZ19jb250cmFkaWN0b3J5X2VudHJpZXNfZm9yX29uZV9sYWJlbF9hcmVfdDAwNDMubXRsIiwibmFtZSI6Im5lZ19jb250cmFkaWN0b3J5X2VudHJpZXNfZm9yX29uZV9sYWJlbF9hcmVfdDAwNDMubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDQzIiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCBhbGwgaG9sZCIsImxpbmUiOm51bGwsInN0YXR1cyI6InR5cGVjaGVja19lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6Im5lZ190aGVfc2FtZV90eXBlZF9lbnRyeV9yZXF1aXJlZF9hbmRfZm9yYmlkZGVuX2lzX3QwMDQzLm10bCIsInNvdXJjZSI6ImZ1biBmPHJlY29yZCBSOiAueyAueDogaTY0LCAhLng6IGk2NCwgLi4gfT4ocjogUikge31cblxuZnVuIG1haW4oKSB7fVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvZ2VuZXJpY3MvbmVnX3RoZV9zYW1lX3R5cGVkX2VudHJ5X3JlcXVpcmVkX2FuZF9mb3JiaWRkZW5faXNfdDAwNDMubXRsIiwibmFtZSI6Im5lZ190aGVfc2FtZV90eXBlZF9lbnRyeV9yZXF1aXJlZF9hbmRfZm9yYmlkZGVuX2lzX3QwMDQzLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJvd19ib3VuZF9uZWdhdGl2ZV9lbnRyaWVzX3NlbGVjdF9ieV9sYWJlbC5tdGwiLCJzb3VyY2UiOiIvLyBSRkMtMDE4OSAobWV0ZWwtY29yZSMxODY2KTogYSByb3cgYm91bmQgbWF5IGNhcnJ5IG5lZ2F0aXZlIGVudHJpZXMsIGAhLnhgIChubyBzdWNoIGxhYmVsKSBhbmRcbi8vIGAhLng6IFRgIChubyBzdWNoIGxhYmVsIG9mIHRoYXQgdHlwZSksIGluIHRoZSBicmFjZXMgb2YgdGhlIHBvc2l0aXZlIG9uZXMuXG5yZWNvcmQgU2Vzc2lvbjxyZWNvcmQgUj4geyBpZDogaTY0LCBkYXRhOiAueyAuLlIgfSB9XG5cbmV4dGVuZDxyZWNvcmQgUjogLnsgLnRva2VuOiBTdHJpbmcsICEuaWQsIC4uIH0+IFNlc3Npb248Li5SPiB7XG4gICAgZnVuIGtpbmQoJnNlbGYpIC0+IGk2NCB7IDEgfVxufVxuZXh0ZW5kPHJlY29yZCBSOiAueyAhLnRva2VuLCAuLiB9PiBTZXNzaW9uPC4uUj4ge1xuICAgIGZ1biBraW5kKCZzZWxmKSAtPiBpNjQgeyAyIH1cbn1cblxuZnVuIHJvdXRlPHJlY29yZCBSOiAueyAucGF0aDogU3RyaW5nLCAhLnRva2VuLCAhLnNlc3Npb246IHU2NCwgLi4gfT4ocjogUikgLT4gU3RyaW5nIHsgci5wYXRoIH1cbmZ1biBvbmx5X29wZW48cmVjb3JkIFI6IC57ICEudG9rZW4sIC4uIH0+KHI6IFIpIC0+IGk2NCB7IDcgfVxuZnVuIG5vdF9hX3U4PHJlY29yZCBSOiAueyAueCwgIS54OiB1OCwgLi4gfT4ocjogUikgLT4gaTY0IHsgMSB9XG5cbmZ1biBtYWluKCkge1xuICAgIGFzc2VydChyb3V0ZSgueyAucGF0aCA9IFwicFwiLCAub3RoZXIgPSAxIH0pID09IFwicFwiKTtcbiAgICBhc3NlcnQocm91dGUoLnsgLnBhdGggPSBcInFcIiwgLnNlc3Npb24gPSBcInNcIiB9KSA9PSBcInFcIik7XG4gICAgYXNzZXJ0KG9ubHlfb3BlbigueyAuYSA9IDEgfSkgPT0gNyk7XG4gICAgYXNzZXJ0KG5vdF9hX3U4KC57IC54ID0gMSB9KSA9PSAxKTtcbiAgICBsZXQgdGFnZ2VkIDo9IFNlc3Npb24oaWQgPSAxLCBkYXRhID0gLnsgLnRva2VuID0gXCJ0XCIgfSk7XG4gICAgbGV0IHBsYWluIDo9IFNlc3Npb24oaWQgPSAyLCBkYXRhID0gLnsgLmNvdW50ID0gMyB9KTtcbiAgICBhc3NlcnQodGFnZ2VkLmtpbmQoKSA9PSAxKTtcbiAgICBhc3NlcnQocGxhaW4ua2luZCgpID09IDIpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvcmVjb3Jkcy9yb3dfYm91bmRfbmVnYXRpdmVfZW50cmllc19zZWxlY3RfYnlfbGFiZWwubXRsIiwibmFtZSI6InJvd19ib3VuZF9uZWdhdGl2ZV9lbnRyaWVzX3NlbGVjdF9ieV9sYWJlbC5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE2XzBfZG90dGVkX2xhYmVsc19uZWdhdGl2ZV9ib3VuZHNfdHVwbGVzX2FuZF9ibG9ja19sb2NhbF9pbXBscy5tdGwiLCJzb3VyY2UiOiIvLyB2MC4xNi4wIGludGVncmF0aW9uOiBkb3R0ZWQgcm93IGxhYmVscyB4IG5lZ2F0aXZlIHJvdy1ib3VuZCBlbnRyaWVzIHggdHVwbGVzIGFzIHJvd3MgeCBhIGJsb2NrLWxvY2FsIGltcGwgeCBmbG93IGFyZ3VtZW50c1xuLy8gb24gQ2xvbmUgYW5kIENvcHkuXG5zdHJ1Y3QgV3JhcHBlcjxUPiBkZXJpdmVzIENsb25lKFQpLCBDb3B5KFQpIHsgdmFsdWU6IFQgfVxuYXNwZWN0IERlc2NyaWJlIHsgZnVuIGRlc2NyaWJlKCZzZWxmKSAtPiBpNjQ7IH1cblxuZnVuIGZpcnN0PHJlY29yZCBSOiAueyAuMDogaTY0LCAhLnNlY3JldCwgLi4gfT4ocjogUikgLT4gaTY0IHsgci4wIH1cbmZ1biBuYW1lZDxyZWNvcmQgUjogLnsgLmlkOiBpNjQsICEuc2VjcmV0LCAuLiB9PihyOiBSKSAtPiBpNjQgeyByLmlkIH1cblxuZnVuIG1haW4oKSB7XG4gICAgY29weSBzdHJ1Y3QgTG9jYWwgeyBuOiBpNjQgfVxuICAgIGV4dGVuZCBMb2NhbDogRGVzY3JpYmUgeyBmdW4gZGVzY3JpYmUoJnNlbGYpIC0+IGk2NCB7IHNlbGYubiB9IH1cbiAgICBsZXQgdyA6PSBXcmFwcGVyKHZhbHVlID0gTG9jYWwobiA9IDEpLm4pO1xuICAgIGxldCB3MiA6PSB3O1xuICAgIGxldCB3MyA6PSB3O1xuICAgIGFzc2VydCh3Mi52YWx1ZSArIHczLnZhbHVlID09IDIpO1xuICAgIGxldCB0IDo9ICg0LCBcInNcIik7XG4gICAgYXNzZXJ0KGZpcnN0KHQpID09IDQpO1xuICAgIGxldCByIDo9IC57IC5pZCA9IDUsIC5sID0gTG9jYWwobiA9IDYpIH07XG4gICAgYXNzZXJ0KG5hbWVkKHIpID09IDUpO1xuICAgIGFzc2VydChyLmwuZGVzY3JpYmUoKSA9PSA2KTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2ludGVncmF0aW9uL3YwXzE2XzBfZG90dGVkX2xhYmVsc19uZWdhdGl2ZV9ib3VuZHNfdHVwbGVzX2FuZF9ibG9ja19sb2NhbF9pbXBscy5tdGwiLCJuYW1lIjoidjBfMTZfMF9kb3R0ZWRfbGFiZWxzX25lZ2F0aXZlX2JvdW5kc190dXBsZXNfYW5kX2Jsb2NrX2xvY2FsX2ltcGxzLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE2XzBfc3ByZWFkc19kb3R0ZWRfbGFiZWxzX25lZ2F0aXZlX2JvdW5kc19hbmRfY29weV9mbG93cy5tdGwiLCJzb3VyY2UiOiIvLyB2MC4xNi4wIGludGVncmF0aW9uOiBkb3R0ZWQgbGFiZWxzIHggbmVnYXRpdmUgcm93IGJvdW5kcyBvdmVyIHJlY29yZHMgYW5kIHR1cGxlcyB4IHNwcmVhZCB0aGVuIHJlcGxhY2UgeCBmbG93IGFyZ3VtZW50cyBhbmRcbi8vIGNvcHkoVCkgeCBkZXJpdmVkIENsb25lIHggYSBibG9jay1sb2NhbCBpbXBsIHggYSBjb3B5IGZ1bmN0aW9uIHgga2V5d29yZCBjYWxscyB4IGEgQ29weSByZXNpZHVhbCB4IHVuZGVjaWRlZCBvd25lcnNoaXAuXG5hc3BlY3QgRGVzY3JpYmUgeyBmdW4gZGVzY3JpYmUoJnNlbGYpIC0+IGk2NDsgfVxuc3RydWN0IEJveGVkPFQ+IGRlcml2ZXMgQ2xvbmUoVCksIENvcHkoVCkgeyB2YWx1ZTogVCB9XG5zdHJ1Y3QgV3JhcHBlcjxUPiBkZXJpdmVzIENsb25lKFQpLCBDb3B5KFQpIHsgdmFsdWU6IFQgfVxuc3RydWN0IFRhZ2dlZDxUPiBkZXJpdmVzIENsb25lKC4uKSwgQ29weSguLikgeyBuOiBpNjQsIHZhbHVlOiBUIH1cblxuZnVuIHNjYWxlKGJ5OiBpNjQsIHg6IGk2NCkgLT4gaTY0IHsgYnkgKiB4IH1cbmZ1biBhcHBseTxyZWNvcmQgUjogLnsgLmY6IGNvcHkgfGk2NHwgLT4gaTY0LCAhLnNlY3JldCwgLi4gfT4ocjogUiwgeDogaTY0KSAtPiBpNjQgeyAoci5mKSh4KSB9XG5mdW4gZmlyc3Q8cmVjb3JkIFI6IC57IC4wOiBpNjQsICEuc2VjcmV0LCAuLiB9PihyOiBSKSAtPiBpNjQgeyByLjAgfVxuZnVuIHJlZ2VuPFQ6IENvcHk+KGI6IEJveGVkPFQ+LCByOiAueyAuazogaTY0IH0pIC0+IGk2NCB7XG4gICAgbGV0IGEgOj0gLnsgLi5yLCAuYiA9IGIgfTtcbiAgICBsZXQgYyA6PSAueyAuLnIsIC5iID0gYiB9O1xuICAgIGEuayArIGMua1xufVxuXG5mdW4gbWFpbigpIHtcbiAgICBzdHJ1Y3QgTG9jYWwgeyBuOiBpNjQgfVxuICAgIGV4dGVuZCBMb2NhbDogRGVzY3JpYmUgeyBmdW4gZGVzY3JpYmUoJnNlbGYpIC0+IGk2NCB7IHNlbGYubiB9IH1cbiAgICBsZXQgaW5jOiBjb3B5IHxpNjR8IC0+IGk2NCA6PSB8eHwgeyB4ICsgMSB9O1xuICAgIGxldCByIDo9IC57IC5mID0gaW5jLCAucCA9IEJveGVkKHZhbHVlID0gMSksIC53ID0gV3JhcHBlcih2YWx1ZSA9IDIpLCAuayA9IDAgfTtcbiAgICBsZXQgcyA6PSAueyAuLnIsIC5rID0gNSB9O1xuICAgIGxldCB0IDo9IC57IC4ucywgLncgPSBXcmFwcGVyKHZhbHVlID0gOSkgfTtcbiAgICBhc3NlcnQoYXBwbHkodCwgc2NhbGUoYnkgPSAyLCB4ID0gMykpID09IDcpO1xuICAgIGxldCBjIDo9IHQudy5jbG9uZSgpO1xuICAgIGFzc2VydChjLnZhbHVlID09IDkpO1xuICAgIGFzc2VydChmaXJzdCgoNCwgXCJzXCIpKSA9PSA0KTtcbiAgICBsZXQgdSA6PSAueyAuLnIsIC5sID0gTG9jYWwobiA9IDMpIH07XG4gICAgYXNzZXJ0KHUubC5kZXNjcmliZSgpID09IDMpO1xuICAgIGFzc2VydChyZWdlbihCb3hlZCh2YWx1ZSA9IDEpLCAueyAuayA9IDIgfSkgPT0gNCk7XG4gICAgbGV0IHcyIDo9IFRhZ2dlZChuID0gMSwgdmFsdWUgPSBcInNcIik7XG4gICAgbGV0IG1vdmVkIDo9IHcyLnZhbHVlO1xuICAgIGxldCBhIDo9IHcyO1xuICAgIGxldCBiIDo9IHcyO1xuICAgIGFzc2VydChhLm4gKyBiLm4gPT0gMik7XG4gICAgYXNzZXJ0KG1vdmVkID09IFwic1wiKTtcbiAgICB2YXIgdzMgOj0gVGFnZ2VkKG4gPSAxLCB2YWx1ZSA9IFwidFwiKTtcbiAgICBsZXQgdGFrZW4gOj0gdzMudmFsdWU7XG4gICAgdzMubiA9IDU7XG4gICAgbGV0IHc0IDo9IHczO1xuICAgIGFzc2VydCh3NC5uICsgdzMubiA9PSAxMCk7XG4gICAgYXNzZXJ0KHRha2VuID09IFwidFwiKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2ludGVncmF0aW9uL3YwXzE2XzBfc3ByZWFkc19kb3R0ZWRfbGFiZWxzX25lZ2F0aXZlX2JvdW5kc19hbmRfY29weV9mbG93cy5tdGwiLCJuYW1lIjoidjBfMTZfMF9zcHJlYWRzX2RvdHRlZF9sYWJlbHNfbmVnYXRpdmVfYm91bmRzX2FuZF9jb3B5X2Zsb3dzLm10bCJ9"></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.generics.row-bounds.legality-9}

A bound with a negative entry must end in `..`: in a closed bound the entry states nothing and is an error (T0043). A label may appear once positively and any number of times
negatively; entries that cannot all hold, such as `.{ .x, !.x, .. }` and `.{ .x: T, !.x: T, .. }`, are an error (T0043), and a negative entry inside an outer `!{ }` is an error
(T0043).

<!-- rfc.py:last_reviewed 7ff6bac2f3c159c0d57a74f61abbe3fcb3000089 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0189](../../../../rfcs/4-implemented/rfc-0189-per-label-negative-row-bounds.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle">
<summary>Tested by (4)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDQzIiwiY29sIjpudWxsLCJjb250YWlucyI6ImRvdWJsZSBuZWdhdGlvbiIsImxpbmUiOm51bGwsInN0YXR1cyI6InR5cGVjaGVja19lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6Im5lZ19hX25lZ2F0aXZlX2VudHJ5X2luc2lkZV9hbl9vdXRlcl9uZWdhdGlvbl9pc190MDA0My5tdGwiLCJzb3VyY2UiOiJmdW4gZjxyZWNvcmQgUjogIXsgIS5hLCAuYiB9PihyOiBSKSB7fVxuXG5mdW4gbWFpbigpIHt9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL3R5cGVjaGVja2luZy9nZW5lcmljcy9uZWdfYV9uZWdhdGl2ZV9lbnRyeV9pbnNpZGVfYW5fb3V0ZXJfbmVnYXRpb25faXNfdDAwNDMubXRsIiwibmFtZSI6Im5lZ19hX25lZ2F0aXZlX2VudHJ5X2luc2lkZV9hbl9vdXRlcl9uZWdhdGlvbl9pc190MDA0My5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJvd19ib3VuZF9uZWdhdGl2ZV9lbnRyaWVzX3NlbGVjdF9ieV9sYWJlbC5tdGwiLCJzb3VyY2UiOiIvLyBSRkMtMDE4OSAobWV0ZWwtY29yZSMxODY2KTogYSByb3cgYm91bmQgbWF5IGNhcnJ5IG5lZ2F0aXZlIGVudHJpZXMsIGAhLnhgIChubyBzdWNoIGxhYmVsKSBhbmRcbi8vIGAhLng6IFRgIChubyBzdWNoIGxhYmVsIG9mIHRoYXQgdHlwZSksIGluIHRoZSBicmFjZXMgb2YgdGhlIHBvc2l0aXZlIG9uZXMuXG5yZWNvcmQgU2Vzc2lvbjxyZWNvcmQgUj4geyBpZDogaTY0LCBkYXRhOiAueyAuLlIgfSB9XG5cbmV4dGVuZDxyZWNvcmQgUjogLnsgLnRva2VuOiBTdHJpbmcsICEuaWQsIC4uIH0+IFNlc3Npb248Li5SPiB7XG4gICAgZnVuIGtpbmQoJnNlbGYpIC0+IGk2NCB7IDEgfVxufVxuZXh0ZW5kPHJlY29yZCBSOiAueyAhLnRva2VuLCAuLiB9PiBTZXNzaW9uPC4uUj4ge1xuICAgIGZ1biBraW5kKCZzZWxmKSAtPiBpNjQgeyAyIH1cbn1cblxuZnVuIHJvdXRlPHJlY29yZCBSOiAueyAucGF0aDogU3RyaW5nLCAhLnRva2VuLCAhLnNlc3Npb246IHU2NCwgLi4gfT4ocjogUikgLT4gU3RyaW5nIHsgci5wYXRoIH1cbmZ1biBvbmx5X29wZW48cmVjb3JkIFI6IC57ICEudG9rZW4sIC4uIH0+KHI6IFIpIC0+IGk2NCB7IDcgfVxuZnVuIG5vdF9hX3U4PHJlY29yZCBSOiAueyAueCwgIS54OiB1OCwgLi4gfT4ocjogUikgLT4gaTY0IHsgMSB9XG5cbmZ1biBtYWluKCkge1xuICAgIGFzc2VydChyb3V0ZSgueyAucGF0aCA9IFwicFwiLCAub3RoZXIgPSAxIH0pID09IFwicFwiKTtcbiAgICBhc3NlcnQocm91dGUoLnsgLnBhdGggPSBcInFcIiwgLnNlc3Npb24gPSBcInNcIiB9KSA9PSBcInFcIik7XG4gICAgYXNzZXJ0KG9ubHlfb3BlbigueyAuYSA9IDEgfSkgPT0gNyk7XG4gICAgYXNzZXJ0KG5vdF9hX3U4KC57IC54ID0gMSB9KSA9PSAxKTtcbiAgICBsZXQgdGFnZ2VkIDo9IFNlc3Npb24oaWQgPSAxLCBkYXRhID0gLnsgLnRva2VuID0gXCJ0XCIgfSk7XG4gICAgbGV0IHBsYWluIDo9IFNlc3Npb24oaWQgPSAyLCBkYXRhID0gLnsgLmNvdW50ID0gMyB9KTtcbiAgICBhc3NlcnQodGFnZ2VkLmtpbmQoKSA9PSAxKTtcbiAgICBhc3NlcnQocGxhaW4ua2luZCgpID09IDIpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvcmVjb3Jkcy9yb3dfYm91bmRfbmVnYXRpdmVfZW50cmllc19zZWxlY3RfYnlfbGFiZWwubXRsIiwibmFtZSI6InJvd19ib3VuZF9uZWdhdGl2ZV9lbnRyaWVzX3NlbGVjdF9ieV9sYWJlbC5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE2XzBfZG90dGVkX2xhYmVsc19uZWdhdGl2ZV9ib3VuZHNfdHVwbGVzX2FuZF9ibG9ja19sb2NhbF9pbXBscy5tdGwiLCJzb3VyY2UiOiIvLyB2MC4xNi4wIGludGVncmF0aW9uOiBkb3R0ZWQgcm93IGxhYmVscyB4IG5lZ2F0aXZlIHJvdy1ib3VuZCBlbnRyaWVzIHggdHVwbGVzIGFzIHJvd3MgeCBhIGJsb2NrLWxvY2FsIGltcGwgeCBmbG93IGFyZ3VtZW50c1xuLy8gb24gQ2xvbmUgYW5kIENvcHkuXG5zdHJ1Y3QgV3JhcHBlcjxUPiBkZXJpdmVzIENsb25lKFQpLCBDb3B5KFQpIHsgdmFsdWU6IFQgfVxuYXNwZWN0IERlc2NyaWJlIHsgZnVuIGRlc2NyaWJlKCZzZWxmKSAtPiBpNjQ7IH1cblxuZnVuIGZpcnN0PHJlY29yZCBSOiAueyAuMDogaTY0LCAhLnNlY3JldCwgLi4gfT4ocjogUikgLT4gaTY0IHsgci4wIH1cbmZ1biBuYW1lZDxyZWNvcmQgUjogLnsgLmlkOiBpNjQsICEuc2VjcmV0LCAuLiB9PihyOiBSKSAtPiBpNjQgeyByLmlkIH1cblxuZnVuIG1haW4oKSB7XG4gICAgY29weSBzdHJ1Y3QgTG9jYWwgeyBuOiBpNjQgfVxuICAgIGV4dGVuZCBMb2NhbDogRGVzY3JpYmUgeyBmdW4gZGVzY3JpYmUoJnNlbGYpIC0+IGk2NCB7IHNlbGYubiB9IH1cbiAgICBsZXQgdyA6PSBXcmFwcGVyKHZhbHVlID0gTG9jYWwobiA9IDEpLm4pO1xuICAgIGxldCB3MiA6PSB3O1xuICAgIGxldCB3MyA6PSB3O1xuICAgIGFzc2VydCh3Mi52YWx1ZSArIHczLnZhbHVlID09IDIpO1xuICAgIGxldCB0IDo9ICg0LCBcInNcIik7XG4gICAgYXNzZXJ0KGZpcnN0KHQpID09IDQpO1xuICAgIGxldCByIDo9IC57IC5pZCA9IDUsIC5sID0gTG9jYWwobiA9IDYpIH07XG4gICAgYXNzZXJ0KG5hbWVkKHIpID09IDUpO1xuICAgIGFzc2VydChyLmwuZGVzY3JpYmUoKSA9PSA2KTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2ludGVncmF0aW9uL3YwXzE2XzBfZG90dGVkX2xhYmVsc19uZWdhdGl2ZV9ib3VuZHNfdHVwbGVzX2FuZF9ibG9ja19sb2NhbF9pbXBscy5tdGwiLCJuYW1lIjoidjBfMTZfMF9kb3R0ZWRfbGFiZWxzX25lZ2F0aXZlX2JvdW5kc190dXBsZXNfYW5kX2Jsb2NrX2xvY2FsX2ltcGxzLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE2XzBfc3ByZWFkc19kb3R0ZWRfbGFiZWxzX25lZ2F0aXZlX2JvdW5kc19hbmRfY29weV9mbG93cy5tdGwiLCJzb3VyY2UiOiIvLyB2MC4xNi4wIGludGVncmF0aW9uOiBkb3R0ZWQgbGFiZWxzIHggbmVnYXRpdmUgcm93IGJvdW5kcyBvdmVyIHJlY29yZHMgYW5kIHR1cGxlcyB4IHNwcmVhZCB0aGVuIHJlcGxhY2UgeCBmbG93IGFyZ3VtZW50cyBhbmRcbi8vIGNvcHkoVCkgeCBkZXJpdmVkIENsb25lIHggYSBibG9jay1sb2NhbCBpbXBsIHggYSBjb3B5IGZ1bmN0aW9uIHgga2V5d29yZCBjYWxscyB4IGEgQ29weSByZXNpZHVhbCB4IHVuZGVjaWRlZCBvd25lcnNoaXAuXG5hc3BlY3QgRGVzY3JpYmUgeyBmdW4gZGVzY3JpYmUoJnNlbGYpIC0+IGk2NDsgfVxuc3RydWN0IEJveGVkPFQ+IGRlcml2ZXMgQ2xvbmUoVCksIENvcHkoVCkgeyB2YWx1ZTogVCB9XG5zdHJ1Y3QgV3JhcHBlcjxUPiBkZXJpdmVzIENsb25lKFQpLCBDb3B5KFQpIHsgdmFsdWU6IFQgfVxuc3RydWN0IFRhZ2dlZDxUPiBkZXJpdmVzIENsb25lKC4uKSwgQ29weSguLikgeyBuOiBpNjQsIHZhbHVlOiBUIH1cblxuZnVuIHNjYWxlKGJ5OiBpNjQsIHg6IGk2NCkgLT4gaTY0IHsgYnkgKiB4IH1cbmZ1biBhcHBseTxyZWNvcmQgUjogLnsgLmY6IGNvcHkgfGk2NHwgLT4gaTY0LCAhLnNlY3JldCwgLi4gfT4ocjogUiwgeDogaTY0KSAtPiBpNjQgeyAoci5mKSh4KSB9XG5mdW4gZmlyc3Q8cmVjb3JkIFI6IC57IC4wOiBpNjQsICEuc2VjcmV0LCAuLiB9PihyOiBSKSAtPiBpNjQgeyByLjAgfVxuZnVuIHJlZ2VuPFQ6IENvcHk+KGI6IEJveGVkPFQ+LCByOiAueyAuazogaTY0IH0pIC0+IGk2NCB7XG4gICAgbGV0IGEgOj0gLnsgLi5yLCAuYiA9IGIgfTtcbiAgICBsZXQgYyA6PSAueyAuLnIsIC5iID0gYiB9O1xuICAgIGEuayArIGMua1xufVxuXG5mdW4gbWFpbigpIHtcbiAgICBzdHJ1Y3QgTG9jYWwgeyBuOiBpNjQgfVxuICAgIGV4dGVuZCBMb2NhbDogRGVzY3JpYmUgeyBmdW4gZGVzY3JpYmUoJnNlbGYpIC0+IGk2NCB7IHNlbGYubiB9IH1cbiAgICBsZXQgaW5jOiBjb3B5IHxpNjR8IC0+IGk2NCA6PSB8eHwgeyB4ICsgMSB9O1xuICAgIGxldCByIDo9IC57IC5mID0gaW5jLCAucCA9IEJveGVkKHZhbHVlID0gMSksIC53ID0gV3JhcHBlcih2YWx1ZSA9IDIpLCAuayA9IDAgfTtcbiAgICBsZXQgcyA6PSAueyAuLnIsIC5rID0gNSB9O1xuICAgIGxldCB0IDo9IC57IC4ucywgLncgPSBXcmFwcGVyKHZhbHVlID0gOSkgfTtcbiAgICBhc3NlcnQoYXBwbHkodCwgc2NhbGUoYnkgPSAyLCB4ID0gMykpID09IDcpO1xuICAgIGxldCBjIDo9IHQudy5jbG9uZSgpO1xuICAgIGFzc2VydChjLnZhbHVlID09IDkpO1xuICAgIGFzc2VydChmaXJzdCgoNCwgXCJzXCIpKSA9PSA0KTtcbiAgICBsZXQgdSA6PSAueyAuLnIsIC5sID0gTG9jYWwobiA9IDMpIH07XG4gICAgYXNzZXJ0KHUubC5kZXNjcmliZSgpID09IDMpO1xuICAgIGFzc2VydChyZWdlbihCb3hlZCh2YWx1ZSA9IDEpLCAueyAuayA9IDIgfSkgPT0gNCk7XG4gICAgbGV0IHcyIDo9IFRhZ2dlZChuID0gMSwgdmFsdWUgPSBcInNcIik7XG4gICAgbGV0IG1vdmVkIDo9IHcyLnZhbHVlO1xuICAgIGxldCBhIDo9IHcyO1xuICAgIGxldCBiIDo9IHcyO1xuICAgIGFzc2VydChhLm4gKyBiLm4gPT0gMik7XG4gICAgYXNzZXJ0KG1vdmVkID09IFwic1wiKTtcbiAgICB2YXIgdzMgOj0gVGFnZ2VkKG4gPSAxLCB2YWx1ZSA9IFwidFwiKTtcbiAgICBsZXQgdGFrZW4gOj0gdzMudmFsdWU7XG4gICAgdzMubiA9IDU7XG4gICAgbGV0IHc0IDo9IHczO1xuICAgIGFzc2VydCh3NC5uICsgdzMubiA9PSAxMCk7XG4gICAgYXNzZXJ0KHRha2VuID09IFwidFwiKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2ludGVncmF0aW9uL3YwXzE2XzBfc3ByZWFkc19kb3R0ZWRfbGFiZWxzX25lZ2F0aXZlX2JvdW5kc19hbmRfY29weV9mbG93cy5tdGwiLCJuYW1lIjoidjBfMTZfMF9zcHJlYWRzX2RvdHRlZF9sYWJlbHNfbmVnYXRpdmVfYm91bmRzX2FuZF9jb3B5X2Zsb3dzLm10bCJ9"></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.generics.row-bounds.legality-10}

A row bound is satisfied only by a type whose interface row has every field the bound lists, at
the stated type where it states one. An argument lacking a listed field is rejected with
`T0012`, naming the missing label; outside the declaring module the diagnostic says the type
has no public field of that name and reveals nothing about private fields.

<!-- rfc.py:last_reviewed 7aae970193f94e38bc185aef533ec5db127b3c47 -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle">
<summary>Tested by (5)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6IjkzX3Jvd19ib3VuZHMubXRsIiwic291cmNlIjoiZnVuIGNsb3NlZF9vazxyZWNvcmQgVDogLnsgLng6IGk2NCwgLnk6IGk2NCB9PihfdmFsdWU6IFQpIC0+IGk2NCB7IDEgfVxuXG5mdW4gb3Blbl9vazxyZWNvcmQgVDogLnsgLng6IGk2NCwgLi4gfT4oX3ZhbHVlOiBUKSAtPiBpNjQgeyAyIH1cblxuZnVuIGxhYmVsX29ubHlfb2s8cmVjb3JkIFQ6IC57IC50b2tlbiB9PihfdmFsdWU6IFQpIC0+IGk2NCB7IDMgfVxuXG5mdW4gbWl4ZWRfb2s8cmVjb3JkIFQ6IC57IC50b2tlbiwgLnk6IGk2NCwgLi4gfT4oX3ZhbHVlOiBUKSAtPiBpNjQgeyA0IH1cblxuZnVuIHdoZXJlX21hcmtlcl9vazxUPihfdmFsdWU6IFQpIC0+IGk2NFxud2hlcmUgcmVjb3JkIFQ6IC57IC54OiBpNjQsIC4uIH0ge1xuICAgIDVcbn1cblxuZnVuIGFueV9yZWNvcmQ8cmVjb3JkIFQ+KF92YWx1ZTogVCkgLT4gaTY0IHsgNiB9XG5cbmZ1biBuZWdfdHlwZWRfb2s8cmVjb3JkIFQ6ICF7IC54OiBmNjQgfT4oX3ZhbHVlOiBUKSAtPiBpNjQgeyA3IH1cblxuZnVuIG5lZ19sYWJlbF9vazxyZWNvcmQgVDogIXsgLnogfT4oX3ZhbHVlOiBUKSAtPiBpNjQgeyA4IH1cblxuZnVuIG1haW4oKSB7XG4gICAgYXNzZXJ0KGNsb3NlZF9vaygueyAueCA9IDEsIC55ID0gMiB9KSA9PSAxKTtcbiAgICBhc3NlcnQob3Blbl9vaygueyAueCA9IDEsIC55ID0gMiwgLmV4dHJhID0gMyB9KSA9PSAyKTtcbiAgICBhc3NlcnQobGFiZWxfb25seV9vaygueyAudG9rZW4gPSBcImlkXCIgfSkgPT0gMyk7XG4gICAgYXNzZXJ0KG1peGVkX29rKC57IC50b2tlbiA9IHRydWUsIC55ID0gOSwgLmV4dHJhID0gMSB9KSA9PSA0KTtcbiAgICBhc3NlcnQod2hlcmVfbWFya2VyX29rKC57IC54ID0gMSwgLmV4dHJhID0gMiB9KSA9PSA1KTtcbiAgICBhc3NlcnQoYW55X3JlY29yZCgueyAuYW55dGhpbmcgPSAxIH0pID09IDYpO1xuICAgIGFzc2VydChuZWdfdHlwZWRfb2soLnsgLnggPSAxIH0pID09IDcpO1xuICAgIGFzc2VydChuZWdfbGFiZWxfb2soLnsgLnggPSAxIH0pID09IDgpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3Ivc3RydWN0cy85M19yb3dfYm91bmRzLm10bCIsIm5hbWUiOiI5M19yb3dfYm91bmRzLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Ijk0X3Jvd19ib3VuZF9maWVsZF9hY2Nlc3MubXRsIiwic291cmNlIjoiLy8gIzY0NTogZG90LWFjY2VzcyB0byBhIGZpZWxkIGV4cGxpY2l0bHkgbmFtZWQgaW4gYSByb3cgYm91bmQsIHRocm91Z2ggYW4gYWJzdHJhY3QsXG4vLyByb3ctYm91bmRlZCBnZW5lcmljIHR5cGUgcGFyYW1ldGVyIFx1MjAxNCBib3RoIGNsb3NlZCBhbmQgb3BlbiBib3VuZHMsIHR5cGVkIGFuZCB1bnR5cGVkXG4vLyBmaWVsZCBmb3JtcywgYW5kIHdyaXRpbmcgdGhyb3VnaCBhIG11dGFibGUgcmVmZXJlbmNlLlxuXG5mdW4gZ2V0X3g8cmVjb3JkIFQ6IC57IC54OiBmNjQgfT4ocDogVCkgLT4gZjY0IHtcbiAgICBwLnhcbn1cblxuZnVuIHNxdWFyZWRfbWFnbml0dWRlPHJlY29yZCBUOiAueyAueDogZjY0LCAueTogZjY0LCAuLiB9PihwOiBUKSAtPiBmNjQge1xuICAgIHAueCAqIHAueCArIHAueSAqIHAueVxufVxuXG5mdW4gZ2V0X25hbWU8cmVjb3JkIFQ6IC57IC5uYW1lLCAuLiB9PihwOiBUKSAtPiBpNjQge1xuICAgIHAubmFtZVxufVxuXG5mdW4gYnVtcDxyZWNvcmQgVDogLnsgLmNvdW50OiBpNjQsIC4uIH0+KHA6ICZ2YXIgVCkge1xuICAgIHAuY291bnQgKz0gMTtcbn1cblxuZnVuIG1haW4oKSB7XG4gICAgYXNzZXJ0KGdldF94KC57IC54ID0gMy4wIH0pID09IDMuMCk7XG4gICAgYXNzZXJ0KHNxdWFyZWRfbWFnbml0dWRlKC57IC54ID0gMy4wLCAueSA9IDQuMCB9KSA9PSAyNS4wKTtcbiAgICBhc3NlcnQoc3F1YXJlZF9tYWduaXR1ZGUoLnsgLnggPSAzLjAsIC55ID0gNC4wLCAuZXh0cmEgPSBcImlnbm9yZWRcIiB9KSA9PSAyNS4wKTtcbiAgICBhc3NlcnQoZ2V0X25hbWUoLnsgLm5hbWUgPSA0MiwgLm90aGVyID0gXCJoaVwiIH0pID09IDQyKTtcblxuICAgIHZhciByIDo9IC57IC5jb3VudCA9IDEgfTtcbiAgICBidW1wKCZ2YXIgcik7XG4gICAgYXNzZXJ0KHIuY291bnQgPT0gMik7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9zdHJ1Y3RzLzk0X3Jvd19ib3VuZF9maWVsZF9hY2Nlc3MubXRsIiwibmFtZSI6Ijk0X3Jvd19ib3VuZF9maWVsZF9hY2Nlc3MubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDEyIiwiY29sIjpudWxsLCJjb250YWlucyI6InJlcXVpcmVzIGxhYmVsIGBhdXRoYCIsImxpbmUiOm51bGwsInN0YXR1cyI6InR5cGVjaGVja19lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6ImFuX2FyZ3VtZW50X2xhY2tpbmdfYV9yb3dfYm91bmRfZmllbGRfaXNfdDAwMTIubXRsIiwic291cmNlIjoiLy8gQSByb3cgYm91bmQgaXMgc2F0aXNmaWVkIG9ubHkgYnkgYSByZWNvcmQgdGhhdCBoYXMgZXZlcnkgZmllbGQgaXQgbGlzdHMuXG5mdW4gbmVlZHNfYXV0aDxyZWNvcmQgUjogLnsgLmF1dGg6IFN0cmluZywgLi4gfT4ocjogUikgLT4gU3RyaW5nIHtcbiAgICByLmF1dGhcbn1cblxuZnVuIG1haW4oKSB7XG4gICAgbmVlZHNfYXV0aCgueyAudXNlciA9IFwiYVwiLnRvX3N0cmluZygpIH0pOyAvLyBFUlJPUltUMDAxMl1cbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL3JlY29yZHMvYW5fYXJndW1lbnRfbGFja2luZ19hX3Jvd19ib3VuZF9maWVsZF9pc190MDAxMi5tdGwiLCJuYW1lIjoiYW5fYXJndW1lbnRfbGFja2luZ19hX3Jvd19ib3VuZF9maWVsZF9pc190MDAxMi5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDEyIiwiY29sIjpudWxsLCJjb250YWlucyI6InJlcXVpcmVzIGxhYmVsIGBhdXRoYCIsImxpbmUiOm51bGwsInN0YXR1cyI6InR5cGVjaGVja19lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6ImFuX2FyZ3VtZW50X2xhY2tpbmdfYV93aGVyZV9ib3VuZF9maWVsZF9pc190MDAxMi5tdGwiLCJzb3VyY2UiOiJyZWNvcmQgQnVpbGRlcjxyZWNvcmQgUj4geyBuYW1lOiBTdHJpbmcsIGRhdGE6IC57IC4uUiB9IH1cblxuZnVuIGF1dGhfb2Y8cmVjb3JkIFI+KGI6IEJ1aWxkZXI8Li5SPikgLT4gU3RyaW5nIHdoZXJlIFIgPSAueyAuYXV0aDogU3RyaW5nLCAuLiB9IHtcbiAgICBiLmRhdGEuYXV0aFxufVxuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgYmFyZSA6PSBCdWlsZGVyKG5hbWUgPSBcImJhcmVcIiwgZGF0YSA9IC57IC5yZXRyaWVzID0gMSB9KTtcbiAgICBsZXQgXyA6PSBhdXRoX29mKGJhcmUpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvcmVjb3Jkcy9hbl9hcmd1bWVudF9sYWNraW5nX2Ffd2hlcmVfYm91bmRfZmllbGRfaXNfdDAwMTIubXRsIiwibmFtZSI6ImFuX2FyZ3VtZW50X2xhY2tpbmdfYV93aGVyZV9ib3VuZF9maWVsZF9pc190MDAxMi5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDEyIiwiY29sIjpudWxsLCJjb250YWlucyI6InRvIGhhdmUgdHlwZSBgU3RyaW5nYCIsImxpbmUiOm51bGwsInN0YXR1cyI6InR5cGVjaGVja19lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6ImFuX2FyZ3VtZW50X3dob3NlX2ZpZWxkX2hhc190aGVfd3JvbmdfdHlwZV9mb3JfYV9yb3dfYm91bmRfaXNfdDAwMTIubXRsIiwic291cmNlIjoiLy8gVGhlIGJvdW5kIGxpc3RzIGAuYXV0aDogU3RyaW5nYDogYSByZWNvcmQgd2hvc2UgYGF1dGhgIGlzIGFuIGk2NCBkb2VzIG5vdCBzYXRpc2Z5IGl0LlxuZnVuIG5lZWRzX2F1dGg8cmVjb3JkIFI6IC57IC5hdXRoOiBTdHJpbmcsIC4uIH0+KHI6IFIpIC0+IFN0cmluZyB7XG4gICAgci5hdXRoXG59XG5cbmZ1biBtYWluKCkge1xuICAgIG5lZWRzX2F1dGgoLnsgLmF1dGggPSAxIH0pO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvcmVjb3Jkcy9hbl9hcmd1bWVudF93aG9zZV9maWVsZF9oYXNfdGhlX3dyb25nX3R5cGVfZm9yX2Ffcm93X2JvdW5kX2lzX3QwMDEyLm10bCIsIm5hbWUiOiJhbl9hcmd1bWVudF93aG9zZV9maWVsZF9oYXNfdGhlX3dyb25nX3R5cGVfZm9yX2Ffcm93X2JvdW5kX2lzX3QwMDEyLm10bCJ9"></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.generics.row-bounds.legality-11}

A bound on a type parameter describes the fields a body may see, not fields it owns: it sees the
type's interface row. Through a value of a declared type parameter `T` with a row bound, a listed
field may be read, copied when its type is `Copy`, and borrowed shared. Assigning it (`p.x = …`,
through `&var T` too) or borrowing it `&var` is rejected with `T0035`; moving a non-`Copy` field out
is a use after move under move checking. A value of an abstract type parameter is never spread by
value (`T0035`). `T` may be a reference, a type with a `Drop` impl, or a type with private linear
fields, and the body is checked once for all of them. Code that owns or writes fields takes an
anonymous record through a row binder ([Row binders](row-binders.md)). `Self` in a structural
`extend` is that impl's own target, and is not affected.

> **Pending** metel-core#2224 the implementation allows writes, `&var` borrows and moves through a bounded `T`.

<!-- rfc.py:last_reviewed cf6d42a6d23b389dd33ce59e522195bc321c75f7 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0254](../../../../rfcs/3-integrated/rfc-0254-universal-row-extraction-and-retiring-record-parameters.md)_</span>
<!-- rfc.py:origins:end -->

</details>
