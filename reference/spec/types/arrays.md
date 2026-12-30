---
sidebar_position: 9
---

# Arrays

## Arrays

> **Pending** metel-core#2594 the compiler still treats `[T]` as a `Copy` view that is held by value and written `Array<T>`, with a bare `[T; N]` to `[T]` coercion; examples elsewhere in this specification still write `[T]` by value until the migration.

[`[T]`](#spec.types.arrays.legality-1), shorthand for `Slice<T>`, is a run of `T`s whose length is not part of its
type. It is [unsized](sized.md): a slice is a reference to one, `&[T]` or `&var [T]`, and the reference carries the
length.

<!-- doc-example: skip reason="pending: metel-core#2594 unsized [T] is not yet implemented" -->
```metel
fun main() -> i64 {
    let a := [1, 2, 3];
    let nums: &[i64] := &a;
    if (nums.len() == 3) { (*nums)[0] } else { 0 }
}
```

Index access uses `[]` with a `u64` index; [a slice place may also be indexed by a half-open range of
`u64`](#spec.types.arrays.legality-3), `&(*s)[1..3]`. Out-of-bounds access causes a panic.

```metel
fun main() -> i64 {
    let nums := [1, 2, 3];
    let first := nums[0];
    return first;
}
```

Arrays are usable in `for-in` loops.

A slice is made by borrowing a `[T; N]`, the target of a `List<T>` (`&*list` or `list.as_slice()`), or a range of
another slice (`&(*s)[1..3]`). It is checked as every reference is: a `&[T]` is shared and `Copy`, and a `&var [T]` is
exclusive, through which an element may be assigned when its type is `Discard`. Array literals produce `[T; N]`
(below), not `[T]`.

Four types hold a run of `T`s. `[T; N]` owns its elements inline, where the value is, with the length in its type.
`&[T]` and `&var [T]` are views of another value's elements, with the length fixed when borrowed. A
[`List<T>`](list.md) owns a growable run in one buffer in the global heap, and a [`Box<[T]>`](box.md) owns a run whose
length is fixed when it is made. `&[T; N]` and `Box<[T; N]>` unsize to `&[T]` and `Box<[T]>`; `List::from(&s)` clones
a slice's elements into a list, `list.into_boxed_slice()` and `b.into_list()` convert between the owning forms, and
nothing else converts.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.arrays.legality-1}

`[T]` is the unsized type `Slice<T>` of [Sized and unsized types](sized.md), never held by value and written only in the
[positions an unsized type may take](sized.md#spec.types.sized.unsized-types.legality-3); `&[T]` is
`Copy`, and `[T]` has no `Deinit`. The long name `Array<T>` for it is retired. Reading through a `&[T]` does not move
the elements out.

<!-- rfc.py:last_reviewed e8e14c6ae5f2bf573be68a5b7f8bf59013cbef8f text=6c1eab27cca7 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0061](../../../rfcs/4-implemented/rfc-0061-structural-aspect-bounds.md), [rfc-0071](../../../rfcs/3-integrated/rfc-0071-ownership-and-move-semantics.md), [rfc-0124](../../../rfcs/3-integrated/rfc-0124-sequence-types-fixed-arrays-slices-and-the-growable-list.md), [rfc-0126](../../../rfcs/4-implemented/rfc-0126-t-as-a-copy-borrowed-view.md), [rfc-0171](../../../rfcs/4-implemented/rfc-0171-prefix-array-type-syntax-t-and-t-n.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (2)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Ijc2X2FycmF5X2Rpc3BsYXlfc3RydWN0dXJhbF9pbXBsLm10bCIsInNvdXJjZSI6ImZ1biBtYWluKCkge1xuICAgIGxldCB4cyA6PSBbMSwgMiwgM107XG4gICAgYXNzZXJ0KHhzLnRvX3N0cmluZygpID09IFwiWzEsIDIsIDNdXCIpO1xuICAgIGFzc2VydChbNCwgNV0udG9fc3RyaW5nKCkgPT0gXCJbNCwgNV1cIik7XG4gICAgYXNzZXJ0KHNob3coWzYsIDddKSA9PSBcIls2LCA3XVwiKTtcbn1cblxuZnVuIHNob3c8VDogRGlzcGxheT4odmFsdWU6IFQpIC0+IFN0cmluZyB7XG4gICAgdmFsdWUudG9fc3RyaW5nKClcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2FzcGVjdHMvNzZfYXJyYXlfZGlzcGxheV9zdHJ1Y3R1cmFsX2ltcGwubXRsIiwibmFtZSI6Ijc2X2FycmF5X2Rpc3BsYXlfc3RydWN0dXJhbF9pbXBsLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Ijc3X2FycmF5X2Nsb25lX3N0cnVjdHVyYWxfaW1wbC5tdGwiLCJzb3VyY2UiOiJzdHJ1Y3QgQm94IHtcbiAgICB2YWx1ZTogaTY0LFxufVxuXG5leHRlbmQgQm94OiBEaXNwbGF5IHtcbiAgICBmdW4gdG9fc3RyaW5nKCZzZWxmKSAtPiBTdHJpbmcge1xuICAgICAgICByZXR1cm4gc2VsZi52YWx1ZS50b19zdHJpbmcoKTtcbiAgICB9XG59XG5cbmV4dGVuZCBCb3g6IENsb25lIHtcbiAgICBmdW4gY2xvbmUoJnNlbGYpIC0+IFNlbGYge1xuICAgICAgICByZXR1cm4gQm94IHsgdmFsdWUgPSBzZWxmLnZhbHVlIH07XG4gICAgfVxufVxuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgeHMgOj0gW0JveCh2YWx1ZSA9IDEpLCBCb3godmFsdWUgPSAyKSwgQm94KHZhbHVlID0gMyldO1xuICAgIGxldCB5cyA6PSB4cy5jbG9uZSgpO1xuICAgIGFzc2VydCh5cy50b19zdHJpbmcoKSA9PSBcIlsxLCAyLCAzXVwiKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2FzcGVjdHMvNzdfYXJyYXlfY2xvbmVfc3RydWN0dXJhbF9pbXBsLm10bCIsIm5hbWUiOiI3N19hcnJheV9jbG9uZV9zdHJ1Y3R1cmFsX2ltcGwubXRsIn0="></details>
</details>
<details class="rigor-fixtures-toggle">
<summary>Not run yet (4)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6IjM4X2J1aWx0aW5zX2xpc3Rfc2xpY2Vfdmlld3MubXRsIiwic291cmNlIjoiLy8gU3BsaXQgZnJvbSAzOF9idWlsdGluczogdGhlc2UgdXNlcyBob2xkIGEgYFtUXWAgYnkgdmFsdWUgb3IgaW5kZXggdGhlIHJlc3VsdCBvZiBgLmFzX3NsaWNlKClgIGRpcmVjdGx5LCB3aGljaCB0aGVcbi8vIHVuc2l6ZWQgYFtUXWAgb2YgbWV0ZWwtY29yZSMyNTk0IHJlamVjdHM7IHRoZXkgbW92ZSB0byBgJltUXWAgd2l0aCB0aGF0IGNoYW5nZS5cbmZ1biBtYWluKCkge1xuICAgIHZhciBsc3Q6IExpc3Q8aTY0PiA6PSBMaXN0OjpuZXcoKTtcbiAgICBsc3QucHVzaCgxMCk7XG4gICAgbHN0LnB1c2goMjApO1xuICAgIC8vIGFzX3NsaWNlIHJldHVybnMgYSBbVF0gdmlld1xuICAgIGxzdC5wdXNoKDk5KTtcbiAgICBsZXQgc2wgOj0gKCZsc3QpLmFzX3NsaWNlKCk7XG4gICAgYXNzZXJ0KHNsWzBdID09IDEwKTtcbiAgICBhc3NlcnQoc2xbMl0gPT0gOTkpO1xuICAgIC8vIExpc3Q6OmZyb20gY29waWVzIGFuIGV4aXN0aW5nIFtUXSBhcnJheVxuICAgIGxldCBzcmM6IFtpNjRdIDo9IFsxLCAyLCAzLCA0LCA1XTtcbiAgICBsZXQgbHN0MiA6PSBMaXN0Ojpmcm9tKHNyYyk7XG4gICAgYXNzZXJ0KGxzdDIubGVuKCkgPT0gNSk7XG4gICAgdmFyIGJ1aWx0OiBMaXN0PGk2ND4gOj0gTGlzdDo6bmV3KCk7XG4gICAgYnVpbHQucHVzaCgxKTtcbiAgICBidWlsdC5wdXNoKDQpO1xuICAgIGJ1aWx0LnB1c2goOSk7XG4gICAgYnVpbHQucHVzaCgxNik7XG4gICAgYnVpbHQucHVzaCgyNSk7XG4gICAgbGV0IGJ1aWx0X2FyciA6PSAoJmJ1aWx0KS5hc19zbGljZSgpO1xuICAgIGFzc2VydChidWlsdF9hcnJbMF0gPT0gMSk7XG4gICAgYXNzZXJ0KGJ1aWx0X2Fycls0XSA9PSAyNSk7XG4gICAgLy8gTGlzdDo6ZnJvbSBvbiBlbXB0eSBhcnJheVxuICAgIGxldCBlbXB0eV9zcmM6IFtpNjRdIDo9IFtdO1xuICAgIGxldCBsc3RfZnJvbV9lbXB0eSA6PSBMaXN0Ojpmcm9tKGVtcHR5X3NyYyk7XG4gICAgYXNzZXJ0KGxzdF9mcm9tX2VtcHR5LmxlbigpID09IDApO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvYnVpbHRpbnMvMzhfYnVpbHRpbnNfbGlzdF9zbGljZV92aWV3cy5tdGwiLCJuYW1lIjoiMzhfYnVpbHRpbnNfbGlzdF9zbGljZV92aWV3cy5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDE5IiwiY29sIjpudWxsLCJjb250YWlucyI6Iml0IGlzIGJvcnJvd2VkIGZyb20gYSBgW1RdYCB2aWV3IiwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoiMzlfYm9ycm93ZWRfYXJyYXlfZm9yX2luX2Nhbm5vdF9tb3ZlX25vbmNvcHkubXRsIiwic291cmNlIjoiZnVuIGZpcnN0PFQ+KGl0ZW1zOiBbVF0pIC0+IFQge1xuICAgIGZvciAoaXRlbSBpbiBpdGVtcykge1xuICAgICAgICByZXR1cm4gaXRlbTtcbiAgICB9XG4gICAgcGFuaWMoXCJlbXB0eVwiKVxufVxuXG5mdW4gbWFpbigpIHsgfVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvbW92ZV9jaGVjay8zOV9ib3Jyb3dlZF9hcnJheV9mb3JfaW5fY2Fubm90X21vdmVfbm9uY29weS5tdGwiLCJuYW1lIjoiMzlfYm9ycm93ZWRfYXJyYXlfZm9yX2luX2Nhbm5vdF9tb3ZlX25vbmNvcHkubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6IjQwX2JvcnJvd2VkX2FycmF5X2Zvcl9pbl9jb3B5X2lzX3ZhbGlkLm10bCIsInNvdXJjZSI6ImZ1biBmaXJzdDxUOiBDb3B5PihpdGVtczogW1RdKSAtPiBUIHtcbiAgICBmb3IgKGl0ZW0gaW4gaXRlbXMpIHtcbiAgICAgICAgcmV0dXJuIGl0ZW07XG4gICAgfVxuICAgIHBhbmljKFwiZW1wdHlcIilcbn1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IHZhbHVlczogW2k2NF0gOj0gWzEsIDIsIDNdO1xuICAgIGFzc2VydChmaXJzdCh2YWx1ZXMpID09IDEpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvbW92ZV9jaGVjay80MF9ib3Jyb3dlZF9hcnJheV9mb3JfaW5fY29weV9pc192YWxpZC5tdGwiLCJuYW1lIjoiNDBfYm9ycm93ZWRfYXJyYXlfZm9yX2luX2NvcHlfaXNfdmFsaWQubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDIzIiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCBhc3NpZ24gdGhyb3VnaCBgW1RdYCIsImxpbmUiOiIyIiwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoicmVsZWFzZV9tYXRyaXhfZGlhZ19hc3NpZ25fdGhyb3VnaF92aWV3Lm10bCIsInNvdXJjZSI6ImZ1biBzZXRfZmlyc3QoeHM6IFtpNjRdKSB7XG4gICAgeHNbMF0gPSA5OyAvLyBFUlJPUltUMDAyM11cbn1cbmZ1biBtYWluKCkge31cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL3JlY29yZHMvcmVsZWFzZV9tYXRyaXhfZGlhZ19hc3NpZ25fdGhyb3VnaF92aWV3Lm10bCIsIm5hbWUiOiJyZWxlYXNlX21hdHJpeF9kaWFnX2Fzc2lnbl90aHJvdWdoX3ZpZXcubXRsIn0="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.arrays.legality-2}

An array index expression must have type `u64`.

<!-- rfc.py:last_reviewed e7d2c1d4 text=0dc8669d5115 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0007](../../../rfcs/4-implemented/rfc-0007-uint-type.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6ImFycmF5IGluZGV4IG11c3QgYmUgdTY0IiwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibmVnXzA0X2FycmF5X25lZ2F0aXZlX2luZGV4Lm10bCIsInNvdXJjZSI6Ii8vIFRZUEVDSEVDS19FUlJPUlthcnJheSBpbmRleCBtdXN0IGJlIHU2NF1cbmZ1biBtYWluKCkge1xuICAgIGxldCBhcnIgOj0gWzEsIDIsIDNdO1xuICAgIGxldCBfeCA6PSBhcnJbLTFdO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvdHlwZXMvbmVnXzA0X2FycmF5X25lZ2F0aXZlX2luZGV4Lm10bCIsIm5hbWUiOiJuZWdfMDRfYXJyYXlfbmVnYXRpdmVfaW5kZXgubXRsIn0="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.arrays.legality-3}

A slice place, `*p` for a pointer `p` to a `[T]`, may also be indexed by a half-open range `a..b` of `u64`; the result
is a place of type `[T]` ([unsized places](sized.md#spec.types.sized.unsized-places.legality-1)). `u64` and
`Range<u64>` are std's two keys for a slice; a key of another type is a module's own
[`SliceIndex`](#spec.types.indexing.legality-1) implementation.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2594" reason="Range indexing of slices is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2594: Range indexing of slices is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Indexing

> **Pending** metel-core#2606 indexing through `SliceIndex`, the index base through `Deref`, and the text ranges are not yet implemented; today `[]` applies to arrays and slices directly.

`[]` is defined from one aspect, [`SliceIndex<S>`](#spec.types.indexing.legality-1), whose `get` returns `None` where
the index does not fit: [`b[k]` is the place `k.get` reaches, and the program panics where it
returns `None`](#spec.types.indexing.legality-2). So `get` is the form of every index that cannot fail, and `[]` the
form that panics. An element index is a `u64` and a range a `Range<u64>`; text takes ranges only
([Text](text.md#spec.types.text.lengths-and-positions.legality-2)). [The base of an index looks through `Deref` as a
method receiver does](../ownership/dereference.md#spec.ownership.dereference.deref-and-derefvar.legality-2), so a list
is indexed `list[i]` and a box `b[i]`.

<!-- doc-example: skip reason="pending: metel-core#2606 SliceIndex and indexing through Deref are not yet implemented" -->
```metel
fun main() {
    var xs: List<i64> := List::new();
    xs.push(1);
    xs.push(2);
    xs[0] = 5;                          // through DerefVar
    let s: &[i64] := &xs;
    assert(s[0] == 5);
    let part: &[i64] := &s[0..1];
    match (s.get(7)) {                  // `s[7]` would panic
        Some { value } => assert(false),
        None => {},
    }
    xs[xs.len() - 1] = 9;               // the key runs before the access
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.indexing.legality-1}

The standard library declares, with the lang key `slice_index`,
`aspect SliceIndex<S: ~Sized> { type Output: ~Sized; fun get(self, s: &S) -> Option<&(s) Self::Output>; fun get_var(self, s: &var S) -> Option<&var(s) Self::Output>; }`.
Its implementations `u64: SliceIndex<[T]>` (`Output = T`, in range when `i < len`), `Range<u64>: SliceIndex<[T]>`
(`Output = [T]`, in range when `a <= b <= len`) and `Range<u64>: SliceIndex<str>` (`Output = str`, in range when the
range is valid for the text) are std's. `[T]` and `str` have `get<I: SliceIndex<S>>(&self, i: I) -> Option<&I::Output>`
and `get_var` likewise, each `i.get(self)` or `i.get_var(self)`. Other implementations follow the orphan rule: a
module may implement `SliceIndex` for a key type of its own.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2606" reason="SliceIndex is not yet declared." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0124](../../../rfcs/3-integrated/rfc-0124-sequence-types-fixed-arrays-slices-and-the-growable-list.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2606: SliceIndex is not yet declared._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.indexing.legality-2}

For an index `b[k]`, the base is found along the chain of [Dereference](../ownership/dereference.md#spec.ownership.dereference.deref-and-derefvar.legality-2):
at each type `S` reached, and for a `[T; N]` at the `[T]` it unsizes to in the same step, the first `S` for which the
type of `k` implements `SliceIndex<S>` is the base, and that implementation and its `Output` are used; the lookup does
not restart if the use then fails. `b[k]` is the place `*r` for the `Some(r)` returned by `k.get_var(&var b)` when the
use is exclusive (an assignment, `&var`, a call of a `&var self` method) and by `k.get(&b)` otherwise. Moving a
non-`Copy` element out of it is an error, and assigning to it needs the element type to be `Discard`, as for every
place behind a reference. A literal index into a `[T; 0]` stays [an error](#spec.types.fixed-size-arrays.legality-9).
Where this chapter states that an index is a `u64` ([legality-2](#spec.types.arrays.legality-2)) or a range of one
([legality-3](#spec.types.arrays.legality-3)), it states std's implementations: a key of any type that implements
`SliceIndex<S>` for the base is accepted, and this rule takes precedence.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2606" reason="Indexing through SliceIndex is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2606: Indexing through SliceIndex is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.indexing.legality-3}

Where the base is a `[T; N]`, a `[T]` behind a reference or the target of an `OwnsTarget` type, and the
implementation is one of std's, `b[k]` is the built-in place projection: its loan is that of the base place. Where
reaching the base or applying the key calls a method, a `deref_var` or `deref` on the chain or the `get_var` or `get`
of a key that is not std's, the loan starts at that call. `xs[0].add(xs.len())` on a `List` is an error, since the
access's `deref_var` starts the exclusive loan before the argument reads `xs`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2606" reason="Indexing through SliceIndex is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2606: Indexing through SliceIndex is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.types.indexing.dynamics-1}

An index is evaluated in the order of the integrated rules: an assignment's right-hand side first, then the base
place, then the key, then the access; the chain's calls and the key's `get` or `get_var` belong to the access and run
after the key. Where the access's `get` or `get_var` returns `None`, the program panics.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2606" reason="Indexing through SliceIndex is not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2606: Indexing through SliceIndex is not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Sequence operations

> **Pending** metel-core#2606 these operations are not yet implemented, and `len()` still returns `i64`.

Every sequence has the same core, on `[T]` through any pointer to it and on `[T; N]` directly; a `List<T>` and a
`Box<[T]>` reach it through their target, since method lookup follows the `Deref` chain:

| Operation | Signature | Out of range |
|---|---|---|
| `len` | `(&self) -> u64` | |
| `is_empty` | `(&self) -> boolean` | |
| `get`, `get_var` | through [`SliceIndex`](#spec.types.indexing.legality-1) | `None` |
| `split_at` | `(&self, i: u64) -> Option<(&[T], &[T])>` | `None` when `i > len` |
| `split_at_var` | `(&var self, i: u64) -> Option<(&var [T], &var [T])>` | `None` when `i > len` |
| `replace` | `(&var self, i: u64, value: T) -> Option<T>`, `T: Discard` | `None`, and `value` is dropped |
| `swap` | `(&var self, i: u64, j: u64)` | panics, before moving anything |

The two halves of `split_at_var` do not overlap and both borrow the receiver, so they may be used together.

> **Pending** metel-core#848 until anchors are checked across calls, `split_at_var` and the other operations that return a reference into their receiver are trusted std code, as the text operations are.
 A
`String` element cannot be moved out by an index; `replace`, `swap` and a list's `pop` move elements.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.sequence-operations.legality-1}

`[T]` has `len(&self) -> u64`, `is_empty(&self) -> boolean`, `split_at(&self, i: u64) -> Option<(&[T], &[T])>`,
`split_at_var(&var self, i: u64) -> Option<(&var [T], &var [T])>`, `swap(&var self, i: u64, j: u64)` and
`replace(&var self, i: u64, value: T) -> Option<T>` with the bound `T: Discard`, and `[T; N]` has them through the
`[T]` it unsizes to: method lookup on a `[T; N]` receiver, after the array's own type, takes that `[T]`. The results
of `split_at` and `split_at_var` borrow the receiver; the two parts of `split_at_var` are disjoint.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2606" reason="The sequence operations are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0124](../../../rfcs/3-integrated/rfc-0124-sequence-types-fixed-arrays-slices-and-the-growable-list.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2606: The sequence operations are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.types.sequence-operations.dynamics-1}

`split_at(i)` and `split_at_var(i)` give the parts `0..i` and `i..len`, or `None` when `i > len`. `swap(i, j)` checks
both indices before moving either, panics if either is out of range, and changes nothing when `i == j`.
`replace(i, value)` stores `value` at `i` and returns the old element, or returns `None` and drops `value` when `i`
is out of range.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2606" reason="The sequence operations are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2606: The sequence operations are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Fixed-size arrays

[`[T; N]` is an array type whose length `N` is a constant expression of type `u64`](#spec.types.fixed-size-arrays.legality-3), evaluated at compile time: a literal, a [constant](../declarations/variables/constants.md), or scalar arithmetic over them (`[u8; 2 * WIDTH]`).
`&[T; N]` [converts to `&[T]` (not the reverse)](#spec.types.fixed-size-arrays.legality-2). `N` is evaluated as a constant is;
variables and run-time expressions are not permitted. In a generic declaration, `N` may also be a
[length parameter](#length-parameters) written bare, `[T; N]` for every `N`.

<!-- doc-example: skip reason="pending: metel-core#2594 the &[T; N] to &[T] conversion is not yet implemented" -->
```metel
fun main() {
    // Repeat construction: every element is the same value.
    let zeros: [i64; 3] := [0; 3];

    // Literal construction with an explicit sized type.
    let ones: [i64; 3] := [1, 2, 3];

    // A borrow converts to &[T] when a &[T] is expected.
    fun first(xs: &[i64]) -> i64 { (*xs)[0] }
    let v := first(&ones);         // &[i64; 3] → &[i64]
}
```

Indexing, range indexing and `for-in` work on `[T; N]` as on a slice: [the index lookup takes the `[T]` the array
unsizes to](#spec.types.indexing.legality-2), so `&a[1..3]` is a `&[i64]`, and method lookup does the same, so
`a.get(0)` and `a.len()` are `[T]`'s methods. Array patterns match arrays of known length (against a [length
parameter](#spec.types.length-parameters.legality-5) they are an error):

```metel
fun sum(xs: [i64; 3]) -> i64 {
    match (xs) {
        [a, b, c] => a + b + c,   // exact-count pattern on [T; 3]
    }
}
```

An unannotated literal such as `[1, 2, 3]` has type `[i64; 3]`: its length is statically
known and it owns its elements. Slices arise only from borrowing, never from a literal. The
`&[T; N]` → `&[T]` conversion applies at the coercion positions where a `&[T]` is expected, such as a `let`/`var`
target, a function argument and a return value.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.fixed-size-arrays.legality-1}

An array literal has fixed-size-array type `[T; N]`, not `[T]`, where `N` is its literal
element count.

<!-- rfc.py:last_reviewed 3d9013f1b03e7f71531bb48fbc486ac02e52b015 text=093cc0e47b41 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0126](../../../rfcs/4-implemented/rfc-0126-t-as-a-copy-borrowed-view.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle">
<summary>Tested by (17)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJlbGVhc2VfbWF0cml4X2FsaWFzX3Jlc2lkdWFsX2FycmF5cy5tdGwiLCJzb3VyY2UiOiJ0eXBlIFBhaXI8VD4gOj0gLnsgLmxlZnQ6IFQsIC5yaWdodDogVCB9O1xudHlwZSBHcmlkIDo9IFtpNjQ7IDNdO1xuc3RydWN0IENlbGwgeyBwdWIgdmFsdWU6IGk2NCwgcHViIGdyaWQ6IEdyaWQgfVxudHlwZSBSZXNpZHVhbDxSPiA6PSAueyAuLlIgfTtcbmZ1biBzd2FwKHA6IFBhaXI8aTY0PikgLT4gUGFpcjxpNjQ+IHsgLnsgLmxlZnQgPSBwLnJpZ2h0LCAucmlnaHQgPSBwLmxlZnQgfSB9XG5mdW4gc3RyaXAoYzogQ2VsbCkgLT4gUmVzaWR1YWw8LnsgLmdyaWQ6IEdyaWQgfT4ge1xuICAgIGxldCAueyAudmFsdWU6IF8sIC4ucmVzdCB9IDo9IGM7XG4gICAgLnsgLi5yZXN0IH1cbn1cbmZ1biBtYWluKCkge1xuICAgIGxldCBzIDo9IHN3YXAoLnsgLmxlZnQgPSAxLCAucmlnaHQgPSAyIH0pO1xuICAgIGFzc2VydChzLmxlZnQgPT0gMik7XG4gICAgbGV0IHIgOj0gc3RyaXAoQ2VsbCh2YWx1ZSA9IDksIGdyaWQgPSBbMSwgMiwgM10pKTtcbiAgICBhc3NlcnQoci5ncmlkWzFdID09IDIpO1xuICAgIGV4dGVuZF9vaygpO1xufVxuZnVuIGV4dGVuZF9vaygpIHtcbiAgICBsZXQgZzogR3JpZCA6PSBbNCwgNSwgNl07XG4gICAgdmFyIHRvdGFsIDo9IDA7XG4gICAgZm9yICh4IGluIGcpIHsgdG90YWwgPSB0b3RhbCArIHg7IH1cbiAgICBhc3NlcnQodG90YWwgPT0gMTUpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvcmVjb3Jkcy9yZWxlYXNlX21hdHJpeF9hbGlhc19yZXNpZHVhbF9hcnJheXMubXRsIiwibmFtZSI6InJlbGVhc2VfbWF0cml4X2FsaWFzX3Jlc2lkdWFsX2FycmF5cy5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJlbGVhc2VfbWF0cml4X2NvbmRpdGlvbmFsX2ltcGxfYXJyYXlfZmllbGQubXRsIiwic291cmNlIjoic3RydWN0IFNlcmllczxSPiB7IHB1YiBwb2ludHM6IFtpNjQ7IDNdLCBwdWIgZXh0cmE6IC57IC4uUiB9IH1cbmV4dGVuZDwuLlI6IC57IC51bml0OiBTdHJpbmcsIC4uIH0+IFNlcmllczxSPiB7IGZ1biB0b3RhbCgmc2VsZikgLT4gaTY0IHsgc2VsZi5wb2ludHNbMF0gKyBzZWxmLnBvaW50c1sxXSArIHNlbGYucG9pbnRzWzJdIH0gfVxuZXh0ZW5kPC4uUjogIXsgLnVuaXQgfT4gU2VyaWVzPFI+IHsgZnVuIHRvdGFsKCZzZWxmKSAtPiBpNjQgeyAwIH0gfVxuZnVuIG1haW4oKSB7XG4gICAgbGV0IGEgOj0gU2VyaWVzKHBvaW50cyA9IFsxLCAyLCAzXSwgZXh0cmEgPSAueyAudW5pdCA9IFwibVwiIH0pO1xuICAgIGxldCBiIDo9IFNlcmllcyhwb2ludHMgPSBbMSwgMiwgM10sIGV4dHJhID0gLnt9KTtcbiAgICBhc3NlcnQoYS50b3RhbCgpID09IDYpO1xuICAgIGFzc2VydChiLnRvdGFsKCkgPT0gMCk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9yZWNvcmRzL3JlbGVhc2VfbWF0cml4X2NvbmRpdGlvbmFsX2ltcGxfYXJyYXlfZmllbGQubXRsIiwibmFtZSI6InJlbGVhc2VfbWF0cml4X2NvbmRpdGlvbmFsX2ltcGxfYXJyYXlfZmllbGQubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6ImFycmF5IGluZGV4IG11c3QgYmUgdTY0IiwibGluZSI6IjMiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJyZWxlYXNlX21hdHJpeF9kaWFnX2FycmF5X2luZGV4X25vdF91NjQubXRsIiwic291cmNlIjoiZnVuIG1haW4oKSB7XG4gICAgbGV0IHhzIDo9IFsxLCAyLCAzXTtcbiAgICBsZXQgeSA6PSB4c1tcImFcIl07IC8vIEVSUk9SW1QwMDAxXVxufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvcmVjb3Jkcy9yZWxlYXNlX21hdHJpeF9kaWFnX2FycmF5X2luZGV4X25vdF91NjQubXRsIiwibmFtZSI6InJlbGVhc2VfbWF0cml4X2RpYWdfYXJyYXlfaW5kZXhfbm90X3U2NC5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCB1bmlmeSIsImxpbmUiOiIyIiwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoicmVsZWFzZV9tYXRyaXhfZGlhZ19hcnJheV9taXhlZF9lbGVtZW50X3R5cGVzLm10bCIsInNvdXJjZSI6ImZ1biBtYWluKCkge1xuICAgIGxldCB4cyA6PSBbMSwgXCJhXCJdOyAvLyBFUlJPUltUMDAwMV1cbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL3JlY29yZHMvcmVsZWFzZV9tYXRyaXhfZGlhZ19hcnJheV9taXhlZF9lbGVtZW50X3R5cGVzLm10bCIsIm5hbWUiOiJyZWxlYXNlX21hdHJpeF9kaWFnX2FycmF5X21peGVkX2VsZW1lbnRfdHlwZXMubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAzIiwiY29sIjpudWxsLCJjb250YWlucyI6Im5vIG1ldGhvZCBgcHVzaGAgb24gYXJyYXkgdHlwZSIsImxpbmUiOiIzIiwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoicmVsZWFzZV9tYXRyaXhfZGlhZ19hcnJheV91bmtub3duX21ldGhvZC5tdGwiLCJzb3VyY2UiOiJmdW4gbWFpbigpIHtcbiAgICBsZXQgeHMgOj0gWzEsIDIsIDNdO1xuICAgIHhzLnB1c2goNCk7IC8vIEVSUk9SW1QwMDAzXVxufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvcmVjb3Jkcy9yZWxlYXNlX21hdHJpeF9kaWFnX2FycmF5X3Vua25vd25fbWV0aG9kLm10bCIsIm5hbWUiOiJyZWxlYXNlX21hdHJpeF9kaWFnX2FycmF5X3Vua25vd25fbWV0aG9kLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCB1bmlmeSIsImxpbmUiOiIzIiwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoicmVsZWFzZV9tYXRyaXhfZGlhZ19mb3Jfb3Zlcl9ub25faXRlcmFibGUubXRsIiwic291cmNlIjoiZnVuIG1haW4oKSB7XG4gICAgbGV0IG4gOj0gNTtcbiAgICBmb3IgKHggaW4gbikgeyB9IC8vIEVSUk9SW1QwMDAxXVxufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvcmVjb3Jkcy9yZWxlYXNlX21hdHJpeF9kaWFnX2Zvcl9vdmVyX25vbl9pdGVyYWJsZS5tdGwiLCJuYW1lIjoicmVsZWFzZV9tYXRyaXhfZGlhZ19mb3Jfb3Zlcl9ub25faXRlcmFibGUubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDE5IiwiY29sIjpudWxsLCJjb250YWlucyI6ImJvcnJvd2VkIGZyb20gYSBgW1RdYCB2aWV3IiwibGluZSI6IjQiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJyZWxlYXNlX21hdHJpeF9kaWFnX3ZpZXdfZWxlbWVudF9tb3ZlLm10bCIsInNvdXJjZSI6InN0cnVjdCBSb3cgeyBwdWIgbmFtZTogU3RyaW5nIH1cbmZ1biBtYWluKCkge1xuICAgIGxldCByb3dzOiBbUm93XSA6PSBbUm93KG5hbWUgPSBcImFcIi50b19zdHJpbmcoKSldO1xuICAgIGZvciAociBpbiByb3dzKSB7IGxldCBuIDo9IHIubmFtZTsgfSAvLyBFUlJPUltUMDAxOV1cbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL3JlY29yZHMvcmVsZWFzZV9tYXRyaXhfZGlhZ192aWV3X2VsZW1lbnRfbW92ZS5tdGwiLCJuYW1lIjoicmVsZWFzZV9tYXRyaXhfZGlhZ192aWV3X2VsZW1lbnRfbW92ZS5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJlbGVhc2VfbWF0cml4X2VtcHR5X3Jlc2lkdWFsX2NvbGxlY3Rpb25zX3BhdHRlcm5zLm10bCIsInNvdXJjZSI6Ii8vIFRoZSByZXN0IG9mIGEgc3RydWN0IHBhdHRlcm4gaXMgYSByZXNpZHVhbCBvZiBpdHMgdHlwZSAoUkZDLTAyNDMsIG1ldGVsLWNvcmUjMjEzOCk7IGFuIG93bmVkXG4vLyBzcHJlYWQgY29udmVydHMgaXQgdG8gdGhlIGFub255bW91cyByZWNvcmQgYSBjb2xsZWN0aW9uIG9mIGAue31gIGhvbGRzLlxuc3RydWN0IFRva2VuIHsgcHViIHZhbHVlOiBTdHJpbmcsIHB1YiBpZDogaTY0IH1cbmZ1biBjb3VudCh4czogWy57fV0pIC0+IGk2NCB7IHhzLmxlbigpIGFzIGk2NCB9XG5mdW4gbWFpbigpIHtcbiAgICBsZXQgYSA6PSBUb2tlbih2YWx1ZSA9IFwiYVwiLnRvX3N0cmluZygpLCBpZCA9IDEpO1xuICAgIGxldCAueyAudmFsdWU6IF8sIC5pZDogXywgLi5lMSB9IDo9IGE7XG4gICAgbGV0IGIgOj0gVG9rZW4odmFsdWUgPSBcImJcIi50b19zdHJpbmcoKSwgaWQgPSAyKTtcbiAgICBsZXQgLnsgLnZhbHVlOiBfLCAuaWQ6IF8sIC4uZTIgfSA6PSBiO1xuICAgIGxldCBlczogWy57fV0gOj0gWy57IC4uZTEgfSwgLnsgLi5lMiB9XTtcbiAgICBhc3NlcnQoY291bnQoZXMpID09IDIpO1xuICAgIGxldCBjIDo9IFRva2VuKHZhbHVlID0gXCJjXCIudG9fc3RyaW5nKCksIGlkID0gMyk7XG4gICAgbGV0IC57IC52YWx1ZTogXywgLmlkOiBfLCAuLmUzIH0gOj0gYztcbiAgICBtYXRjaCAoZTMpIHsgd2hvbGUgPT4geyBsZXQgX3c6IC57fSA6PSAueyAuLndob2xlIH07IH0gfVxufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvcmVjb3Jkcy9yZWxlYXNlX21hdHJpeF9lbXB0eV9yZXNpZHVhbF9jb2xsZWN0aW9uc19wYXR0ZXJucy5tdGwiLCJuYW1lIjoicmVsZWFzZV9tYXRyaXhfZW1wdHlfcmVzaWR1YWxfY29sbGVjdGlvbnNfcGF0dGVybnMubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJlbGVhc2VfbWF0cml4X29wZW5fcm93X2FycmF5X2FsbF9jb3B5Lm10bCIsInNvdXJjZSI6ImZ1biBoZWFkPC4uUj4odjogLnsgLnhzOiBbaTY0OyAzXSwgUiB9KSAtPiBpNjQgd2hlcmUgUjogQ29weSB7XG4gICAgbGV0IHcgOj0gdjtcbiAgICB2LnhzWzBdICsgdy54c1sxXVxufVxuZnVuIG1haW4oKSB7IGFzc2VydChoZWFkKC57IC54cyA9IFsxLCAyLCAzXSwgLmZsYWcgPSB0cnVlIH0pID09IDMpOyB9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9yZWNvcmRzL3JlbGVhc2VfbWF0cml4X29wZW5fcm93X2FycmF5X2FsbF9jb3B5Lm10bCIsIm5hbWUiOiJyZWxlYXNlX21hdHJpeF9vcGVuX3Jvd19hcnJheV9hbGxfY29weS5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJlbGVhc2VfbWF0cml4X3BhdHRlcm5zX29wZW5fcm93c19hcnJheXMubXRsIiwic291cmNlIjoiZW51bSBTaGFwZSB7IENpcmNsZSB7IHI6IGk2NCwgdGFnOiBTdHJpbmcgfSwgU3F1YXJlIHsgczogaTY0LCB0YWc6IFN0cmluZyB9IH1cbnN0cnVjdCBJdGVtIHsgcHViIGlkOiBpNjQsIHB1YiBzaGFwZTogW2k2NDsgMl0gfVxuZnVuIGFyZWEoczogU2hhcGUpIC0+IGk2NCB7XG4gICAgbWF0Y2ggKHMpIHtcbiAgICAgICAgU2hhcGU6OkNpcmNsZSB7IHIsIHRhZyB9ID0+IHIgKiAzICsgdGFnLmxlbigpLFxuICAgICAgICBTaGFwZTo6U3F1YXJlIHsgcywgdGFnIH0gPT4gcyAqIHMgKyB0YWcubGVuKCksXG4gICAgfVxufVxuZnVuIHRvdGFsPC4uUj4odjogLnsgLm46IGk2NCwgUiB9KSAtPiBpNjQgd2hlcmUgUjogQ29weSB7XG4gICAgbWF0Y2ggKHYpIHsgLnsgLm4sIC4ucmVzdCB9ID0+IG4gfVxufVxuZnVuIG1haW4oKSB7XG4gICAgYXNzZXJ0KGFyZWEoU2hhcGU6OkNpcmNsZShyID0gMiwgdGFnID0gXCJhYlwiKSkgPT0gOCk7XG4gICAgYXNzZXJ0KGFyZWEoU2hhcGU6OlNxdWFyZShzID0gMywgdGFnID0gXCJcIikpID09IDkpO1xuICAgIGFzc2VydCh0b3RhbCgueyAubiA9IDUsIC5mbGFnID0gdHJ1ZSB9KSA9PSA1KTtcbiAgICBsZXQgaXQgOj0gSXRlbShpZCA9IDEsIHNoYXBlID0gWzIsIDNdKTtcbiAgICBtYXRjaCAoaXQuc2hhcGUpIHsgW2EsIGJdID0+IGFzc2VydChhICsgYiA9PSA1KSB9XG4gICAgbGV0IHI6IE9wdGlvbjwueyAubjogaTY0IH0+IDo9IE9wdGlvbjo6U29tZSh2YWx1ZSA9IC57IC5uID0gNCB9KTtcbiAgICBtYXRjaCAocikgeyBPcHRpb246OlNvbWUgeyB2YWx1ZSB9ID0+IGFzc2VydCh2YWx1ZS5uID09IDQpLCBOb25lID0+IGFzc2VydChmYWxzZSkgfVxufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvcmVjb3Jkcy9yZWxlYXNlX21hdHJpeF9wYXR0ZXJuc19vcGVuX3Jvd3NfYXJyYXlzLm10bCIsIm5hbWUiOiJyZWxlYXNlX21hdHJpeF9wYXR0ZXJuc19vcGVuX3Jvd3NfYXJyYXlzLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJlbGVhc2VfbWF0cml4X3Jlc2lkdWFsX2FycmF5X2NhcHR1cmVzLm10bCIsInNvdXJjZSI6InN0cnVjdCBDb3VudGVyIHsgcHViIG46IGk2NCwgcHViIGxhYmVsOiBTdHJpbmcgfVxuZnVuIG1haW4oKSB7XG4gICAgbGV0IGMgOj0gQ291bnRlcihuID0gMSwgbGFiZWwgPSBcImNcIik7XG4gICAgbGV0IC57IC5sYWJlbCwgLi5yZXN0IH0gOj0gYztcbiAgICBsZXQgZiA6PSBbcmVzdF0gb25jZSB8fCB7IHJlc3QubiArIDEgfTtcbiAgICBhc3NlcnQoZigpID09IDIpO1xuICAgIGFzc2VydChsYWJlbCA9PSBcImNcIik7XG4gICAgbGV0IGFycjogW2k2NDsgM10gOj0gWzEsIDIsIDNdO1xuICAgIGxldCBnIDo9IFthcnJdIHx8IHsgYXJyWzBdICsgYXJyWzJdIH07XG4gICAgYXNzZXJ0KGcoKSA9PSA0KTtcbiAgICBhc3NlcnQoZygpID09IDQpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvcmVjb3Jkcy9yZWxlYXNlX21hdHJpeF9yZXNpZHVhbF9hcnJheV9jYXB0dXJlcy5tdGwiLCJuYW1lIjoicmVsZWFzZV9tYXRyaXhfcmVzaWR1YWxfYXJyYXlfY2FwdHVyZXMubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJlbGVhc2VfbWF0cml4X3Jlc3RfYXJyYXlfZmllbGRzLm10bCIsInNvdXJjZSI6InN0cnVjdCBGcmFtZSB7IHB1YiByb3dzOiBbaTY0OyAzXSwgcHViIGxhYmVsOiBTdHJpbmcgfVxuc3RydWN0IEdyaWQgeyBwdWIgY2VsbHM6IFtpNjQ7IDNdIH1cbmZ1biBjb25zdW1lKGc6IEdyaWQpIC0+IGk2NCB7IGcuY2VsbHNbMF0gfVxuZnVuIHJlc3Rfcm93cygpIHtcbiAgICBsZXQgZiA6PSBGcmFtZShyb3dzID0gWzEsIDIsIDNdLCBsYWJlbCA9IFwiZlwiKTtcbiAgICBsZXQgLnsgLmxhYmVsLCAuLnJlc3QgfSA6PSBmO1xuICAgIGFzc2VydChsYWJlbCA9PSBcImZcIik7XG4gICAgdmFyIHRvdGFsIDo9IDA7XG4gICAgZm9yIChyIGluIHJlc3Qucm93cykgeyB0b3RhbCA9IHRvdGFsICsgcjsgfVxuICAgIGFzc2VydCh0b3RhbCA9PSA2KTtcbn1cbmZ1biBlbXB0eV9yZXN0KCkge1xuICAgIGxldCBnIDo9IEdyaWQoY2VsbHMgPSBbNywgOCwgOV0pO1xuICAgIGxldCAueyAuY2VsbHMsIC4ucmVzdCB9IDo9IGc7XG4gICAgYXNzZXJ0KGNlbGxzWzJdID09IDkpO1xuICAgIGxldCBhZ2FpbiA6PSBHcmlkKGNlbGxzID0gY2VsbHMpO1xuICAgIGFzc2VydChjb25zdW1lKGFnYWluKSA9PSA3KTtcbn1cbmZ1biBtYWluKCkge1xuICAgIHJlc3Rfcm93cygpO1xuICAgIGVtcHR5X3Jlc3QoKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL3JlY29yZHMvcmVsZWFzZV9tYXRyaXhfcmVzdF9hcnJheV9maWVsZHMubXRsIiwibmFtZSI6InJlbGVhc2VfbWF0cml4X3Jlc3RfYXJyYXlfZmllbGRzLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJlbGVhc2VfbWF0cml4X3Jlc3RfZHluX2NvbGxlY3Rpb25zLm10bCIsInNvdXJjZSI6Ii8vIFJQIHggRFksIFJQIHggQ08sIEVSIHggUE0sIEVSIHggQ08sIEFSIHggT1csIEFSIHggR0FcbmFzcGVjdCBOYW1lIHsgZnVuIG5hbWUoJnNlbGYpIC0+IFN0cmluZzsgfVxuc3RydWN0IFVzZXIgeyBwdWIgaWQ6IGk2NCwgcHViIG5hbWU6IFN0cmluZywgcHViIHRhZ3M6IFtTdHJpbmc7IDJdIH1cbmV4dGVuZDwuLlI6IC57IC5uYW1lOiBTdHJpbmcsIC4uIH0+IC57IFIgfTogTmFtZSB7IGZ1biBuYW1lKCZzZWxmKSAtPiBTdHJpbmcgeyBzZWxmLm5hbWUuY2xvbmUoKSB9IH1cbmZ1biBmaXJzdDxUOiBDb3B5Pih4czogW1Q7IDJdKSAtPiBUIHsgeHNbMF0gfVxuZnVuIG1haW4oKSB7XG4gICAgbGV0IHUgOj0gVXNlcihpZCA9IDEsIG5hbWUgPSBcImFublwiLCB0YWdzID0gW1wiYVwiLCBcImJcIl0pO1xuICAgIGxldCAueyAuaWQsIC4ucmVzdCB9IDo9IHU7XG4gICAgbGV0IHJvdyA6PSAueyAuLnJlc3QgfTtcbiAgICBsZXQgZDogJmR5biBOYW1lIDo9ICZyb3c7XG4gICAgYXNzZXJ0KGQubmFtZSgpID09IFwiYW5uXCIpO1xuICAgIGFzc2VydChpZCA9PSAxKTtcbiAgICBsZXQgdXNlcnMgOj0gW1VzZXIoaWQgPSAyLCBuYW1lID0gXCJiXCIsIHRhZ3MgPSBbXCJ4XCIsIFwieVwiXSksIFVzZXIoaWQgPSAzLCBuYW1lID0gXCJjXCIsIHRhZ3MgPSBbXCJwXCIsIFwicVwiXSldO1xuICAgIHZhciBpZHMgOj0gMDtcbiAgICBmb3IgKHcgaW4gdXNlcnMpIHsgaWRzID0gaWRzICsgdy5pZDsgfVxuICAgIGFzc2VydChpZHMgPT0gNSk7XG4gICAgbGV0IHQgOj0gVXNlcihpZCA9IDQsIG5hbWUgPSBcImRcIiwgdGFncyA9IFtcIm1cIiwgXCJuXCJdKTtcbiAgICBsZXQgdGFncyA6PSB0LnRhZ3M7XG4gICAgbGV0IG5hbWUgOj0gdC5uYW1lO1xuICAgIGFzc2VydCh0YWdzWzBdID09IFwibVwiKTtcbiAgICBhc3NlcnQobmFtZSA9PSBcImRcIik7XG4gICAgYXNzZXJ0KGZpcnN0KFs1LCA2XSkgPT0gNSk7XG4gICAgbGV0IC57IC5pZDogXywgLm5hbWU6IF8sIC50YWdzOiBfLCAuLmVtcHR5IH0gOj0gVXNlcihpZCA9IDUsIG5hbWUgPSBcImVcIiwgdGFncyA9IFtcInVcIiwgXCJ2XCJdKTtcbiAgICBsZXQgX2U6IC57fSA6PSAueyAuLmVtcHR5IH07XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9yZWNvcmRzL3JlbGVhc2VfbWF0cml4X3Jlc3RfZHluX2NvbGxlY3Rpb25zLm10bCIsIm5hbWUiOiJyZWxlYXNlX21hdHJpeF9yZXN0X2R5bl9jb2xsZWN0aW9ucy5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJlbGVhc2VfbWF0cml4X3JpZ2lkX2dlbmVyaWNfYXJyYXlfYm9kaWVzLm10bCIsInNvdXJjZSI6ImZ1biBmaXJzdF90d288VDogQ29weT4oeHM6IFtUOyAzXSkgLT4gW1Q7IDJdIHsgW3hzWzBdLCB4c1sxXV0gfVxuZnVuIG1haW4oKSB7XG4gICAgbGV0IGYgOj0gZmlyc3RfdHdvKFs0LCA1LCA2XSk7XG4gICAgYXNzZXJ0KGZbMV0gPT0gNSk7XG4gICAgbGV0IGcgOj0gZmlyc3RfdHdvKFt0cnVlLCBmYWxzZSwgdHJ1ZV0pO1xuICAgIGFzc2VydChnWzBdKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL3JlY29yZHMvcmVsZWFzZV9tYXRyaXhfcmlnaWRfZ2VuZXJpY19hcnJheV9ib2RpZXMubXRsIiwibmFtZSI6InJlbGVhc2VfbWF0cml4X3JpZ2lkX2dlbmVyaWNfYXJyYXlfYm9kaWVzLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjMiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJyZWxlYXNlX21hdHJpeF9zaXplZF9hcnJheV9sZW5ndGhfbWlzbWF0Y2gubXRsIiwic291cmNlIjoic3RydWN0IFNhbXBsZXMgeyBwdWIgdmFsdWVzOiBbaTY0OyAzXSB9XG5mdW4gbWFpbigpIHtcbiAgICBsZXQgcyA6PSBTYW1wbGVzKHZhbHVlcyA9IFsxLCAyXSk7IC8vIEVSUk9SW1QwMDAxXVxufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvcmVjb3Jkcy9yZWxlYXNlX21hdHJpeF9zaXplZF9hcnJheV9sZW5ndGhfbWlzbWF0Y2gubXRsIiwibmFtZSI6InJlbGVhc2VfbWF0cml4X3NpemVkX2FycmF5X2xlbmd0aF9taXNtYXRjaC5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGxpYjo6e0V2ZW50LCBldmVudHMsIHdlaWdodCwgRG9jLCBtYWtlLCBmaXJzdF9nZW5lcmljfTtcbmZ1biBtYWluKCkge1xuICAgIHZhciB0b3RhbCA6PSAwO1xuICAgIGZvciAoZSBpbiBldmVudHMoKSkgeyB0b3RhbCA9IHRvdGFsICsgd2VpZ2h0KGUpOyB9XG4gICAgYXNzZXJ0KHRvdGFsID09IDEwKTtcbiAgICBsZXQgZCA6PSBtYWtlKCk7XG4gICAgbGV0IHRpdGxlIDo9IGQudGl0bGU7XG4gICAgbGV0IHBhZ2VzIDo9IGQucGFnZXM7XG4gICAgYXNzZXJ0KHRpdGxlID09IFwidFwiKTtcbiAgICBhc3NlcnQoZmlyc3RfZ2VuZXJpYyhwYWdlcykgPT0gMyk7XG59XG4ifSx7Im5hbWUiOiJsaWIubXRsIiwic291cmNlIjoicHViIGVudW0gRXZlbnQgeyBDbGljayB7IHg6IGk2NCwgeTogaTY0IH0sIEtleSB7IGNvZGU6IGk2NCB9IH1cbnB1YiBmdW4gZXZlbnRzKCkgLT4gW0V2ZW50OyAyXSB7IFtFdmVudDo6Q2xpY2soeCA9IDEsIHkgPSAyKSwgRXZlbnQ6OktleShjb2RlID0gNyldIH1cbnB1YiBmdW4gd2VpZ2h0KGU6IEV2ZW50KSAtPiBpNjQge1xuICAgIG1hdGNoIChlKSB7IEV2ZW50OjpDbGljayB7IHgsIHkgfSA9PiB4ICsgeSwgRXZlbnQ6OktleSB7IGNvZGUgfSA9PiBjb2RlIH1cbn1cbnB1YiBzdHJ1Y3QgRG9jIHsgcHViIHRpdGxlOiBTdHJpbmcsIHB1YiBwYWdlczogW2k2NDsgMl0gfVxucHViIGZ1biBtYWtlKCkgLT4gRG9jIHsgRG9jKHRpdGxlID0gXCJ0XCIudG9fc3RyaW5nKCksIHBhZ2VzID0gWzMsIDRdKSB9XG5wdWIgZnVuIGZpcnN0X2dlbmVyaWM8VDogQ29weT4oeHM6IFtUOyAyXSkgLT4gVCB7IHhzWzBdIH1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvbW9kdWxlX3NlbWFudGljcy9yZWxlYXNlX21hdHJpeF9lbnVtX2FycmF5X2dlbmVyaWNfYWNyb3NzX21vZHVsZXMiLCJuYW1lIjoicmVsZWFzZV9tYXRyaXhfZW51bV9hcnJheV9nZW5lcmljX2Fjcm9zc19tb2R1bGVzIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IHNoYXBlczo6e0ZyYW1lLCBXZWlnaCwgc3RyaXBfbGFiZWwsIHRvdGFsLCBlbXB0eV9hZnRlcn07XG5mdW4gbWFpbigpIHtcbiAgICBsZXQgZiA6PSBGcmFtZShwdWJsaWNfcm93cyA9IFsxLCAyLCAzXSwgbGFiZWwgPSBcInhcIik7XG4gICAgbGV0IHN0cmlwcGVkIDo9IHN0cmlwX2xhYmVsKGYpO1xuICAgIGFzc2VydChzdHJpcHBlZC5wdWJsaWNfcm93c1syXSA9PSAzKTtcbiAgICBhc3NlcnQodG90YWwoc3RyaXBwZWQpID09IDYpO1xuICAgIGFzc2VydCh0b3RhbCgueyAucHVibGljX3Jvd3MgPSBbNCwgNSwgNl0sIC5leHRyYSA9IHRydWUgfSkgPT0gMTUpO1xuICAgIGxldCBlIDo9IGVtcHR5X2FmdGVyKC57IC5sYWJlbCA9IFwiZ29uZVwiLnRvX3N0cmluZygpIH0pO1xuICAgIGFzc2VydChlLndlaWdoKCkgPT0gMSk7XG4gICAgYXNzZXJ0KHN0cmlwcGVkLndlaWdoKCkgPT0gMSk7XG59XG4ifSx7Im5hbWUiOiJzaGFwZXMubXRsIiwic291cmNlIjoicHViIHN0cnVjdCBGcmFtZSB7IHB1YiBwdWJsaWNfcm93czogW2k2NDsgM10sIHB1YiBsYWJlbDogU3RyaW5nIH1cbnB1YiBhc3BlY3QgV2VpZ2ggeyBmdW4gd2VpZ2goJnNlbGYpIC0+IGk2NDsgfVxuZXh0ZW5kPC4uUj4gLnsgUiB9OiBXZWlnaCB3aGVyZSBSOiBDb3B5IHsgZnVuIHdlaWdoKCZzZWxmKSAtPiBpNjQgeyAxIH0gfVxucHViIGZ1biBzdHJpcF9sYWJlbChmOiBGcmFtZSkgLT4gLnsgLnB1YmxpY19yb3dzOiBbaTY0OyAzXSB9IHtcbiAgICBsZXQgLnsgLmxhYmVsOiBfLCAuLnJlc3QgfSA6PSBmO1xuICAgIC57IC4ucmVzdCB9XG59XG5wdWIgZnVuIHRvdGFsPC4uUj4odjogLnsgLnB1YmxpY19yb3dzOiBbaTY0OyAzXSwgUiB9KSAtPiBpNjQgd2hlcmUgUjogQ29weSB7XG4gICAgdi5wdWJsaWNfcm93c1swXSArIHYucHVibGljX3Jvd3NbMV0gKyB2LnB1YmxpY19yb3dzWzJdXG59XG5wdWIgZnVuIGVtcHR5X2FmdGVyPC4uUiwgLi5SZXN0Pih2OiAueyBSIH0pIC0+IC57IFJlc3QgfSB3aGVyZSBSID0gLnsgLmxhYmVsOiBTdHJpbmcsIFJlc3QgfSB7XG4gICAgbGV0IC57IC5sYWJlbDogXywgLi5yZXN0IH0gOj0gdjtcbiAgICByZXN0XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL21vZHVsZV9zZW1hbnRpY3MvcmVsZWFzZV9tYXRyaXhfcmVjb3JkX3Jvd3NfYWNyb3NzX21vZHVsZXMiLCJuYW1lIjoicmVsZWFzZV9tYXRyaXhfcmVjb3JkX3Jvd3NfYWNyb3NzX21vZHVsZXMifQ=="></details>
</details>
<p class="rigor-backlink"><em>Not run yet</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InN0YWdlM18wNF9zaXplZF9hcnJheXMubXRsIiwic291cmNlIjoiLy8gU3RhZ2UgMzogZml4ZWQtc2l6ZSBhcnJheSB0eXBlIFtUOyBOXVxuLy9cbi8vIFtleHByOyBOXSAgY29uc3RydWN0cyBhIFNpemVkQXJyYXkuXG4vLyBbVDsgTl0gICAgIGlzIHRoZSB0eXBlIGFubm90YXRpb24gc3ludGF4LlxuLy8gW1Q7IE5dIGNvZXJjZXMgdG8gW1RdIChvbmUtZGlyZWN0aW9uYWwpLlxuLy8gSW5kZXhpbmcgW1Q7IE5dIHlpZWxkcyBULlxuLy8gZm9yLWluIG92ZXIgW1Q7IE5dIHlpZWxkcyBULlxuLy8gUGF0dGVybiBbYSwgYiwgY10gbWF0Y2hlcyBbVDsgM10gZXhhY3RseS5cbi8vIFBhdHRlcm4gW2hlYWQsIC4ucmVzdF0gbWF0Y2hlcyBhbnkgYXJyYXkuXG5cbmZ1biBzdW0zKHhzOiBbaTY0OyAzXSkgLT4gaTY0IHtcbiAgICB4c1swXSArIHhzWzFdICsgeHNbMl1cbn1cblxubGV0IHplcm9zOiBbaTY0OyAzXSA6PSBbMDsgM107XG5sZXQgb25lczogIFtpNjQ7IDNdIDo9IFsxLCAyLCAzXTtcbmxldCByZXN1bHQ6IGk2NCA6PSBzdW0zKG9uZXMpO1xuXG4vLyBDb2VyY2lvbjogW1Q7IE5dIGNvZXJjZXMgdG8gW1RdIHdoZW4gcGFzc2VkIGFzIFtUXSBhcmd1bWVudC5cbmZ1biBmaXJzdCh4czogW2k2NF0pIC0+IGk2NCB7IHhzWzBdIH1cbmxldCBjb2VyY2VkOiBpNjQgOj0gZmlyc3QoemVyb3MpO1xuXG4vLyBGb3ItaW4gb3ZlciBzaXplZCBhcnJheS5cbmZ1biB0b3RhbCh4czogW2k2NDsgM10pIC0+IGk2NCB7XG4gICAgdmFyIGFjYyA6PSAwO1xuICAgIGZvciAoeCBpbiB4cykge1xuICAgICAgICBhY2MgKz0geDtcbiAgICB9XG4gICAgYWNjXG59XG5cbi8vIGxlbigpIGlzIGF2YWlsYWJsZSBvbiBzaXplZCBhcnJheXMuXG5mdW4gc2l6ZWRfbGVuKHhzOiBbaTY0OyAzXSkgLT4gaTY0IHsgeHMubGVuKCkgfVxubGV0IF9uOiBpNjQgOj0gc2l6ZWRfbGVuKG9uZXMpO1xuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvdHlwZXMvc3RhZ2UzXzA0X3NpemVkX2FycmF5cy5tdGwiLCJuYW1lIjoic3RhZ2UzXzA0X3NpemVkX2FycmF5cy5tdGwifQ=="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.fixed-size-arrays.legality-2}

A `&[T; N]` or `&var [T; N]` implicitly converts to `&[T]` or `&var [T]` at the positions of the
[unsizing conversion](sized.md#spec.types.sized.unsizing.legality-1), and only there. A bare `[T; N]` does not convert to `[T]`, which
has no values, and the reverse conversion is not permitted.

<!-- rfc.py:last_reviewed e8e14c6ae5f2bf573be68a5b7f8bf59013cbef8f text=869512f5ee5d -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0053](../../../rfcs/4-implemented/rfc-0053-fixed-size-arrays.md), [rfc-0126](../../../rfcs/4-implemented/rfc-0126-t-as-a-copy-borrowed-view.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (2)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6ImFic3RyYWN0X2luZGV4ZWRfYXNzaWdubWVudF9vcmRlci5tdGwiLCJzb3VyY2UiOiJmdW4gcmhzPFQ+KHZhbHVlOiBULCBtYXJrOiAmdmFyIGk2NCkgLT4gVCB7XG4gICAgKm1hcmsgPSAqbWFyayAqIDEwICsgMTtcbiAgICB2YWx1ZVxufVxuXG5mdW4gaW5kZXgobWFyazogJnZhciBpNjQpIC0+IHU2NCB7XG4gICAgKm1hcmsgPSAqbWFyayAqIDEwICsgMjtcbiAgICAwdTY0XG59XG5cbmZ1biB3cml0ZTxUPih2YWx1ZXM6ICZ2YXIgW1Q7IDFdLCB2YWx1ZTogVCwgbWFyazogJnZhciBpNjQpIHtcbiAgICB2YWx1ZXNbaW5kZXgobWFyayldID0gcmhzKHZhbHVlLCBtYXJrKTtcbn1cblxuZnVuIG1haW4oKSB7XG4gICAgdmFyIHZhbHVlcyA6PSBbMF07XG4gICAgdmFyIG1hcmsgOj0gMDtcbiAgICB3cml0ZSgmdmFyIHZhbHVlcywgNywgJnZhciBtYXJrKTtcbiAgICBhc3NlcnQobWFyayA9PSAxMik7XG4gICAgYXNzZXJ0KHZhbHVlc1swdTY0XSA9PSA3KTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL21vdmVfY2hlY2svYWJzdHJhY3RfaW5kZXhlZF9hc3NpZ25tZW50X29yZGVyLm10bCIsIm5hbWUiOiJhYnN0cmFjdF9pbmRleGVkX2Fzc2lnbm1lbnRfb3JkZXIubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6ImFic3RyYWN0X3RlbXBvcmFyeV9hcnJheV9pbmRleC5tdGwiLCJzb3VyY2UiOiJmdW4gcG9zaXRpb248VD4odW51c2VkOiBULCBtYXJrOiAmdmFyIGk2NCkgLT4gdTY0IHtcbiAgICAqbWFyayA9ICptYXJrICogMTAgKyAyO1xuICAgIDB1NjRcbn1cblxuZnVuIGVsZW1lbnQ8VD4odW51c2VkOiBULCBtYXJrOiAmdmFyIGk2NCkgLT4gaTY0IHtcbiAgICAqbWFyayA9ICptYXJrICogMTAgKyAxO1xuICAgIDdcbn1cblxuZnVuIGNvcGllZDxUOiBDb3B5Pih2YWx1ZTogVCwgaW5kZXg6IHU2NCkgLT4gVCB7XG4gICAgW3ZhbHVlLCB2YWx1ZV1baW5kZXhdXG59XG5cbmZ1biBvcmRlcmVkPFQ+KHZhbHVlOiBULCBvdGhlcjogVCwgbWFyazogJnZhciBpNjQpIC0+IGk2NCB7XG4gICAgW2VsZW1lbnQodmFsdWUsIG1hcmspLCAwXVtwb3NpdGlvbihvdGhlciwgbWFyayldXG59XG5cbmZ1biBib3Jyb3dlZDxUPih2YWx1ZTogVCwgb3RoZXI6IFQsIG1hcms6ICZ2YXIgaTY0KSAtPiBpNjQge1xuICAgICgmW2VsZW1lbnQodmFsdWUsIG1hcmspLCAwXSlbcG9zaXRpb24ob3RoZXIsIG1hcmspXVxufVxuXG5mdW4gbWFpbigpIHtcbiAgICBhc3NlcnQoY29waWVkKDksIDF1NjQpID09IDkpO1xuICAgIHZhciBtYXJrIDo9IDA7XG4gICAgYXNzZXJ0KG9yZGVyZWQoMCwgMCwgJnZhciBtYXJrKSA9PSA3KTtcbiAgICBhc3NlcnQobWFyayA9PSAxMik7XG4gICAgbWFyayA9IDA7XG4gICAgYXNzZXJ0KGJvcnJvd2VkKDAsIDAsICZ2YXIgbWFyaykgPT0gNyk7XG4gICAgYXNzZXJ0KG1hcmsgPT0gMTIpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvbW92ZV9jaGVjay9hYnN0cmFjdF90ZW1wb3JhcnlfYXJyYXlfaW5kZXgubXRsIiwibmFtZSI6ImFic3RyYWN0X3RlbXBvcmFyeV9hcnJheV9pbmRleC5tdGwifQ=="></details>
</details>
<details class="rigor-fixtures-toggle" open>
<summary>Not run yet (3)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6IjQwX2JvcnJvd2VkX2FycmF5X2Zvcl9pbl9jb3B5X2lzX3ZhbGlkLm10bCIsInNvdXJjZSI6ImZ1biBmaXJzdDxUOiBDb3B5PihpdGVtczogW1RdKSAtPiBUIHtcbiAgICBmb3IgKGl0ZW0gaW4gaXRlbXMpIHtcbiAgICAgICAgcmV0dXJuIGl0ZW07XG4gICAgfVxuICAgIHBhbmljKFwiZW1wdHlcIilcbn1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IHZhbHVlczogW2k2NF0gOj0gWzEsIDIsIDNdO1xuICAgIGFzc2VydChmaXJzdCh2YWx1ZXMpID09IDEpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvbW92ZV9jaGVjay80MF9ib3Jyb3dlZF9hcnJheV9mb3JfaW5fY29weV9pc192YWxpZC5tdGwiLCJuYW1lIjoiNDBfYm9ycm93ZWRfYXJyYXlfZm9yX2luX2NvcHlfaXNfdmFsaWQubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InN0YWdlM18wNF9zaXplZF9hcnJheXMubXRsIiwic291cmNlIjoiLy8gU3RhZ2UgMzogZml4ZWQtc2l6ZSBhcnJheSB0eXBlIFtUOyBOXVxuLy9cbi8vIFtleHByOyBOXSAgY29uc3RydWN0cyBhIFNpemVkQXJyYXkuXG4vLyBbVDsgTl0gICAgIGlzIHRoZSB0eXBlIGFubm90YXRpb24gc3ludGF4LlxuLy8gW1Q7IE5dIGNvZXJjZXMgdG8gW1RdIChvbmUtZGlyZWN0aW9uYWwpLlxuLy8gSW5kZXhpbmcgW1Q7IE5dIHlpZWxkcyBULlxuLy8gZm9yLWluIG92ZXIgW1Q7IE5dIHlpZWxkcyBULlxuLy8gUGF0dGVybiBbYSwgYiwgY10gbWF0Y2hlcyBbVDsgM10gZXhhY3RseS5cbi8vIFBhdHRlcm4gW2hlYWQsIC4ucmVzdF0gbWF0Y2hlcyBhbnkgYXJyYXkuXG5cbmZ1biBzdW0zKHhzOiBbaTY0OyAzXSkgLT4gaTY0IHtcbiAgICB4c1swXSArIHhzWzFdICsgeHNbMl1cbn1cblxubGV0IHplcm9zOiBbaTY0OyAzXSA6PSBbMDsgM107XG5sZXQgb25lczogIFtpNjQ7IDNdIDo9IFsxLCAyLCAzXTtcbmxldCByZXN1bHQ6IGk2NCA6PSBzdW0zKG9uZXMpO1xuXG4vLyBDb2VyY2lvbjogW1Q7IE5dIGNvZXJjZXMgdG8gW1RdIHdoZW4gcGFzc2VkIGFzIFtUXSBhcmd1bWVudC5cbmZ1biBmaXJzdCh4czogW2k2NF0pIC0+IGk2NCB7IHhzWzBdIH1cbmxldCBjb2VyY2VkOiBpNjQgOj0gZmlyc3QoemVyb3MpO1xuXG4vLyBGb3ItaW4gb3ZlciBzaXplZCBhcnJheS5cbmZ1biB0b3RhbCh4czogW2k2NDsgM10pIC0+IGk2NCB7XG4gICAgdmFyIGFjYyA6PSAwO1xuICAgIGZvciAoeCBpbiB4cykge1xuICAgICAgICBhY2MgKz0geDtcbiAgICB9XG4gICAgYWNjXG59XG5cbi8vIGxlbigpIGlzIGF2YWlsYWJsZSBvbiBzaXplZCBhcnJheXMuXG5mdW4gc2l6ZWRfbGVuKHhzOiBbaTY0OyAzXSkgLT4gaTY0IHsgeHMubGVuKCkgfVxubGV0IF9uOiBpNjQgOj0gc2l6ZWRfbGVuKG9uZXMpO1xuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvdHlwZXMvc3RhZ2UzXzA0X3NpemVkX2FycmF5cy5tdGwiLCJuYW1lIjoic3RhZ2UzXzA0X3NpemVkX2FycmF5cy5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjQiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJzdGFnZTNfbmVnXzEwX3NpemVkX2FycmF5X2R5bmFtaWNfdG9fZml4ZWQubXRsIiwic291cmNlIjoiLy8gQSBkeW5hbWljIGFycmF5IGhhcyBubyBzdGF0aWNhbGx5IGtub3duIGxlbmd0aCBhbmQgY2Fubm90IHNhdGlzZnkgW1Q7IE5dLlxuZnVuIG1haW4oKSB7XG4gICAgbGV0IGR5bmFtaWM6IFtpNjRdIDo9IFsxLCAyLCAzXTtcbiAgICBsZXQgZml4ZWQ6IFtpNjQ7IDNdIDo9IGR5bmFtaWM7ICAvLyBFUlJPUltUMDAwMV1cbiAgICBwcmludGxuKGZpeGVkWzBdLnRvX3N0cmluZygpKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL3R5cGVzL3N0YWdlM19uZWdfMTBfc2l6ZWRfYXJyYXlfZHluYW1pY190b19maXhlZC5tdGwiLCJuYW1lIjoic3RhZ2UzX25lZ18xMF9zaXplZF9hcnJheV9keW5hbWljX3RvX2ZpeGVkLm10bCJ9"></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.fixed-size-arrays.legality-3}

> **Pending** metel-core#2568 array lengths and repeat counts are still integer literals in the current interpreter.

`[T; N]` is a fixed-size-array type when `N` is a constant expression of type `u64`
([Constants](../declarations/variables/constants.md#spec.declarations.variables.constants.legality-3)).
The element type and the length's value both participate in type identity, including for
`[T; 0]`, so `[u8; 1 + 1]` is `[u8; 2]`. A literal length that does not fit `u64` is `P0002`.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 text=ac66a2441401 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0053](../../../rfcs/4-implemented/rfc-0053-fixed-size-arrays.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (3)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6IjEzX3NpemVkX2FycmF5X2V4dGVuZGVkLm10bCIsInNvdXJjZSI6ImZ1biBtYWluKCkge1xuICAgIC8vIEVtcHR5IHNpemVkIGFycmF5IFtUOyAwXSBcdTIwMTQgbGVuKCkgcmV0dXJucyAwLlxuICAgIGxldCBlbXB0eTogW2k2NDsgMF0gOj0gWzA7IDBdO1xuICAgIGFzc2VydChlbXB0eS5sZW4oKSA9PSAwKTtcblxuICAgIC8vIFNpbmdsZS1lbGVtZW50IHNpemVkIGFycmF5LlxuICAgIGxldCBzaW5nbGU6IFtpNjQ7IDFdIDo9IFs0Ml07XG4gICAgYXNzZXJ0KHNpbmdsZVswXSA9PSA0Mik7XG5cbiAgICAvLyBSZXBlYXQgd2l0aCBhIG5vbi10cml2aWFsIGV4cHJlc3Npb24uXG4gICAgbGV0IGNvbXB1dGVkOiBbaTY0OyAzXSA6PSBbMiArIDM7IDNdO1xuICAgIGFzc2VydChjb21wdXRlZFswXSA9PSA1KTtcbiAgICBhc3NlcnQoY29tcHV0ZWRbMV0gPT0gNSk7XG4gICAgYXNzZXJ0KGNvbXB1dGVkWzJdID09IDUpO1xuXG4gICAgLy8gTXV0YXRpb24gb2YgYSBzaXplZCBhcnJheSBlbGVtZW50LlxuICAgIHZhciBhcnI6IFtpNjQ7IDNdIDo9IFsxLCAyLCAzXTtcbiAgICBhcnJbMV0gPSA5OTtcbiAgICBhc3NlcnQoYXJyWzBdID09IDEpO1xuICAgIGFzc2VydChhcnJbMV0gPT0gOTkpO1xuICAgIGFzc2VydChhcnJbMl0gPT0gMyk7XG5cbiAgICAvLyBDb2VyY2lvbjogW1Q7IE5dIGl0ZXJhdGVzIHZpYSBmb3ItaW4gKHNhbWUgYXMgW1RdKS5cbiAgICBsZXQgc2l6ZWQ6IFtpNjQ7IDRdIDo9IFsxMCwgMjAsIDMwLCA0MF07XG4gICAgdmFyIGR5bl9zdW0gOj0gMDtcbiAgICBmb3IgKHggaW4gc2l6ZWQpIHtcbiAgICAgICAgZHluX3N1bSArPSB4O1xuICAgIH1cbiAgICBhc3NlcnQoZHluX3N1bSA9PSAxMDApO1xuXG4gICAgLy8gUGF0dGVybjogLi5yZXN0IGlzIGVtcHR5IHdoZW4gb25seSBvbmUgZWxlbWVudCBpbiB0aGUgc2l6ZWQgYXJyYXkuXG4gICAgbGV0IGFycjE6IFtpNjQ7IDFdIDo9IFs0Ml07XG4gICAgbGV0IHJlc3RfZW1wdHkgOj0gbWF0Y2ggKGFycjEpIHtcbiAgICAgICAgW2hlYWQsIC4ucmVzdF0gPT4ge1xuICAgICAgICAgICAgdmFyIGNudCA6PSAwO1xuICAgICAgICAgICAgZm9yIChfIGluIHJlc3QpIHsgY250ICs9IDE7IH1cbiAgICAgICAgICAgIGhlYWQgKyBjbnRcbiAgICAgICAgfSxcbiAgICB9O1xuICAgIGFzc2VydChyZXN0X2VtcHR5ID09IDQyKTtcblxuICAgIC8vIFBhdHRlcm46IC4ucmVzdCBjb2xsZWN0cyByZW1haW5pbmcgZWxlbWVudHMuXG4gICAgbGV0IGFycjI6IFtpNjQ7IDRdIDo9IFsxLCAyLCAzLCA0XTtcbiAgICBsZXQgcmVzdF9zdW0gOj0gbWF0Y2ggKGFycjIpIHtcbiAgICAgICAgW19hLCBfYiwgLi5yZXN0XSA9PiByZXN0WzBdICsgcmVzdFsxXSxcbiAgICB9O1xuICAgIGFzc2VydChyZXN0X3N1bSA9PSA3KTtcblxuICAgIC8vIEV4YWN0LWNvdW50IHBhdHRlcm46IGVsZW1lbnQgYmluZGluZ3MgYXJlIGNvcnJlY3QuXG4gICAgbGV0IGNvb3JkczogW2k2NDsgM10gOj0gWzMsIDQsIDBdO1xuICAgIGxldCBkaXN0X3NxIDo9IG1hdGNoIChjb29yZHMpIHtcbiAgICAgICAgW3gsIHksIF96XSA9PiB4ICogeCArIHkgKiB5LFxuICAgIH07XG4gICAgYXNzZXJ0KGRpc3Rfc3EgPT0gMjUpO1xuXG4gICAgLy8gZm9yLWluIG92ZXIgYSByZXBlYXQtY29uc3RydWN0ZWQgc2l6ZWQgYXJyYXkuXG4gICAgdmFyIHRvdGFsIDo9IDA7XG4gICAgZm9yICh2IGluIFs3OyA1XSkge1xuICAgICAgICB0b3RhbCArPSB2O1xuICAgIH1cbiAgICBhc3NlcnQodG90YWwgPT0gMzUpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvdHlwZXMvMTNfc2l6ZWRfYXJyYXlfZXh0ZW5kZWQubXRsIiwibmFtZSI6IjEzX3NpemVkX2FycmF5X2V4dGVuZGVkLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjIiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJzdGFnZTNfbmVnXzA3X3NpemVkX2FycmF5X25fbWlzbWF0Y2gubXRsIiwic291cmNlIjoiLy8gW2V4cHI7IE5dIHdpdGggYW5ub3RhdGlvbiBbVDsgTV0gd2hlcmUgTiBcdTIyNjAgTSBtdXN0IGJlIHJlamVjdGVkLlxubGV0IHg6IFtpNjQ7IDNdIDo9IFswOyA0XTsgIC8vIEVSUk9SW1QwMDAxXVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvdHlwZXMvc3RhZ2UzX25lZ18wN19zaXplZF9hcnJheV9uX21pc21hdGNoLm10bCIsIm5hbWUiOiJzdGFnZTNfbmVnXzA3X3NpemVkX2FycmF5X25fbWlzbWF0Y2gubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjIiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJzdGFnZTNfbmVnXzA4X3NpemVkX2FycmF5X2VsZW1fbWlzbWF0Y2gubXRsIiwic291cmNlIjoiLy8gRWxlbWVudCB0eXBlIG1pc21hdGNoIGluIHJlcGVhdCBjb25zdHJ1Y3Rpb246IFtib29sZWFuOyAzXSBjYW5ub3Qgc2F0aXNmeSBbaTY0OyAzXS5cbmxldCB4OiBbaTY0OyAzXSA6PSBbdHJ1ZTsgM107ICAvLyBFUlJPUltUMDAwMV1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL3R5cGVzL3N0YWdlM19uZWdfMDhfc2l6ZWRfYXJyYXlfZWxlbV9taXNtYXRjaC5tdGwiLCJuYW1lIjoic3RhZ2UzX25lZ18wOF9zaXplZF9hcnJheV9lbGVtX21pc21hdGNoLm10bCJ9"></details>
</details>
<p class="rigor-backlink"><em>Not run yet</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InN0YWdlM18wNF9zaXplZF9hcnJheXMubXRsIiwic291cmNlIjoiLy8gU3RhZ2UgMzogZml4ZWQtc2l6ZSBhcnJheSB0eXBlIFtUOyBOXVxuLy9cbi8vIFtleHByOyBOXSAgY29uc3RydWN0cyBhIFNpemVkQXJyYXkuXG4vLyBbVDsgTl0gICAgIGlzIHRoZSB0eXBlIGFubm90YXRpb24gc3ludGF4LlxuLy8gW1Q7IE5dIGNvZXJjZXMgdG8gW1RdIChvbmUtZGlyZWN0aW9uYWwpLlxuLy8gSW5kZXhpbmcgW1Q7IE5dIHlpZWxkcyBULlxuLy8gZm9yLWluIG92ZXIgW1Q7IE5dIHlpZWxkcyBULlxuLy8gUGF0dGVybiBbYSwgYiwgY10gbWF0Y2hlcyBbVDsgM10gZXhhY3RseS5cbi8vIFBhdHRlcm4gW2hlYWQsIC4ucmVzdF0gbWF0Y2hlcyBhbnkgYXJyYXkuXG5cbmZ1biBzdW0zKHhzOiBbaTY0OyAzXSkgLT4gaTY0IHtcbiAgICB4c1swXSArIHhzWzFdICsgeHNbMl1cbn1cblxubGV0IHplcm9zOiBbaTY0OyAzXSA6PSBbMDsgM107XG5sZXQgb25lczogIFtpNjQ7IDNdIDo9IFsxLCAyLCAzXTtcbmxldCByZXN1bHQ6IGk2NCA6PSBzdW0zKG9uZXMpO1xuXG4vLyBDb2VyY2lvbjogW1Q7IE5dIGNvZXJjZXMgdG8gW1RdIHdoZW4gcGFzc2VkIGFzIFtUXSBhcmd1bWVudC5cbmZ1biBmaXJzdCh4czogW2k2NF0pIC0+IGk2NCB7IHhzWzBdIH1cbmxldCBjb2VyY2VkOiBpNjQgOj0gZmlyc3QoemVyb3MpO1xuXG4vLyBGb3ItaW4gb3ZlciBzaXplZCBhcnJheS5cbmZ1biB0b3RhbCh4czogW2k2NDsgM10pIC0+IGk2NCB7XG4gICAgdmFyIGFjYyA6PSAwO1xuICAgIGZvciAoeCBpbiB4cykge1xuICAgICAgICBhY2MgKz0geDtcbiAgICB9XG4gICAgYWNjXG59XG5cbi8vIGxlbigpIGlzIGF2YWlsYWJsZSBvbiBzaXplZCBhcnJheXMuXG5mdW4gc2l6ZWRfbGVuKHhzOiBbaTY0OyAzXSkgLT4gaTY0IHsgeHMubGVuKCkgfVxubGV0IF9uOiBpNjQgOj0gc2l6ZWRfbGVuKG9uZXMpO1xuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvdHlwZXMvc3RhZ2UzXzA0X3NpemVkX2FycmF5cy5tdGwiLCJuYW1lIjoic3RhZ2UzXzA0X3NpemVkX2FycmF5cy5tdGwifQ=="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.fixed-size-arrays.legality-10}

A repeat count `N` is a constant expression of type `u64`, like an array length, and its value decides
the rules below. In a repeat array expression `[expr; N]` with `N` greater than one, the type of `expr` must be `Copy`: the element is duplicated without running any `clone`. With `N` of zero or one it is not duplicated and needs no bound.

<!-- rfc.py:last_reviewed 3d9013f1b03e7f71531bb48fbc486ac02e52b015 text=7be59d5d7636 -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (2)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6ImFycmF5X3JlcGVhdF9vZl9hX2NvcHlfZWxlbWVudF9vcl9sZW5ndGhfb25lX2lzX2FjY2VwdGVkLm10bCIsInNvdXJjZSI6InN0cnVjdCBUb2tlbiB7IGlkOiBpNjQgfVxuY29weSBzdHJ1Y3QgQ2VsbCB7IHY6IGk2NCB9XG5cbmZ1biBtYWluKCkge1xuICAgIGxldCBhIDo9IFswOyAzXTtcbiAgICBsZXQgYiA6PSBbQ2VsbCh2ID0gMik7IDJdO1xuICAgIGxldCBjIDo9IFtUb2tlbihpZCA9IDEpOyAxXTtcbiAgICBhc3NlcnQoYVsyXSA9PSAwICYmIGJbMV0udiA9PSAyICYmIGNbMF0uaWQgPT0gMSk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9hc3BlY3RzL2FycmF5X3JlcGVhdF9vZl9hX2NvcHlfZWxlbWVudF9vcl9sZW5ndGhfb25lX2lzX2FjY2VwdGVkLm10bCIsIm5hbWUiOiJhcnJheV9yZXBlYXRfb2ZfYV9jb3B5X2VsZW1lbnRfb3JfbGVuZ3RoX29uZV9pc19hY2NlcHRlZC5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDEyIiwiY29sIjpudWxsLCJjb250YWlucyI6Im11c3QgYmUgYENvcHlgIiwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoiYXJyYXlfcmVwZWF0X29mX2Ffbm9uX2NvcHlfZWxlbWVudF9pc190MDAxMi5tdGwiLCJzb3VyY2UiOiJzdHJ1Y3QgVG9rZW4geyBpZDogaTY0IH1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IGEgOj0gW1Rva2VuKGlkID0gMSk7IDNdOyAvLyBFUlJPUltUMDAxMl1cbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL2FzcGVjdHMvYXJyYXlfcmVwZWF0X29mX2Ffbm9uX2NvcHlfZWxlbWVudF9pc190MDAxMi5tdGwiLCJuYW1lIjoiYXJyYXlfcmVwZWF0X29mX2Ffbm9uX2NvcHlfZWxlbWVudF9pc190MDAxMi5tdGwifQ=="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Dynamic Semantics {#spec.types.fixed-size-arrays.dynamics-1}

A repeat array expression `[expr; N]` evaluates `expr` once. With `N` greater than one it copies
the result to produce all `N` elements; with `N` of one the result is moved into the single element;
with `N` of zero the result is dropped.

<!-- rfc.py:last_reviewed e7d2c1d4 text=3d3b50d18a57 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0053](../../../rfcs/4-implemented/rfc-0053-fixed-size-arrays.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6ImZpeGVkX2FycmF5X3JlcGVhdF9ldmFsdWF0ZXNfb25jZS5tdGwiLCJzb3VyY2UiOiJmdW4gbWFpbigpIHtcbiAgICB2YXIgY2FsbHMgOj0gMDtcbiAgICB2YXIgY2FsbHNfcmVmOiAmdmFyIGk2NCA6PSAmdmFyIGNhbGxzO1xuICAgIHZhciBuZXh0IDo9IFsmdmFyIGNhbGxzX3JlZl0gdmFyIHx8IC0+IGk2NCB7XG4gICAgICAgICpjYWxsc19yZWYgKz0gMTtcbiAgICAgICAgKmNhbGxzX3JlZlxuICAgIH07XG4gICAgbGV0IHZhbHVlczogW2k2NDsgM10gOj0gW25leHQoKTsgM107XG4gICAgYXNzZXJ0KGNhbGxzID09IDEpO1xuICAgIGFzc2VydCh2YWx1ZXNbMF0gPT0gMSk7XG4gICAgYXNzZXJ0KHZhbHVlc1sxXSA9PSAxKTtcbiAgICBhc3NlcnQodmFsdWVzWzJdID09IDEpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvdHlwZXMvZml4ZWRfYXJyYXlfcmVwZWF0X2V2YWx1YXRlc19vbmNlLm10bCIsIm5hbWUiOiJmaXhlZF9hcnJheV9yZXBlYXRfZXZhbHVhdGVzX29uY2UubXRsIn0="></details>
<!-- rfc.py:fixtures:end -->

##### Dynamic Semantics {#spec.types.fixed-size-arrays.dynamics-2}

Dropping a `[T; N]` drops its elements in index order.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2606" reason="The element drop order of arrays is not yet fixed by a fixture." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2606: The element drop order of arrays is not yet fixed by a fixture._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.fixed-size-arrays.legality-4}

Where `[T; N]` is expected, an array literal is accepted only when it contains exactly
`N` elements of type `T`.

<!-- rfc.py:last_reviewed 3d9013f1b03e7f71531bb48fbc486ac02e52b015 text=e294a1f600df -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0053](../../../rfcs/4-implemented/rfc-0053-fixed-size-arrays.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (3)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJlbGVhc2VfbWF0cml4X2FycmF5X3BhdHRlcm5fY2FsbGJhY2subXRsIiwic291cmNlIjoic3RydWN0IEJhdGNoIHsgcHViIHNhbXBsZXM6IFtpNjQ7IDNdLCBwdWIgbGFiZWw6IFN0cmluZyB9XG50eXBlIFNhbXBsZXMgOj0gW2k2NDsgM107XG50eXBlIFN1bSA6PSBvbmNlIGZ1bigpOiBpNjQ7XG5cbmZ1biBzdW1faGVhZDwuLlI+KHZhbHVlOiAueyAuc2FtcGxlczogU2FtcGxlcywgUiB9KSAtPiBpNjQgd2hlcmUgUjogQ29weSB7XG4gICAgdmFyIHRvdGFsIDo9IDA7XG4gICAgZm9yIChzYW1wbGUgaW4gdmFsdWUuc2FtcGxlcykgeyB0b3RhbCA9IHRvdGFsICsgc2FtcGxlOyB9XG4gICAgdG90YWxcbn1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IGJhdGNoIDo9IEJhdGNoKHNhbXBsZXMgPSBbMSwgMiwgM10sIGxhYmVsID0gXCJiYXRjaFwiKTtcbiAgICAvLyBUaGUgcmVzdCBvZiBhIHN0cnVjdCBpcyBhIHJlc2lkdWFsIChSRkMtMDI0MywgbWV0ZWwtY29yZSMyMTM4KTsgaXRzIG93bmVkIHNwcmVhZCBpcyB0aGVcbiAgICAvLyBhbm9ueW1vdXMgcmVjb3JkIGEgcm93IHBhcmFtZXRlciBhbmQgc3RkJ3Mgcm93IGBDbG9uZWAgdGFrZS5cbiAgICBsZXQgLnsgLmxhYmVsLCAuLnJlc2lkdWFsIH0gOj0gYmF0Y2g7XG4gICAgbGV0IHJlc3QgOj0gLnsgLi5yZXNpZHVhbCB9O1xuICAgIGFzc2VydChsYWJlbCA9PSBcImJhdGNoXCIpO1xuICAgIGxldCBjb3BpZWQgOj0gcmVzdC5jbG9uZSgpO1xuICAgIGxldCBjYWxsYmFjazogU3VtIDo9IFtjb3BpZWRdIG9uY2UgfHwgeyBzdW1faGVhZChjb3BpZWQpIH07XG4gICAgYXNzZXJ0KGNhbGxiYWNrKCkgPT0gNik7XG4gICAgYXNzZXJ0KHN1bV9oZWFkKC57IC5zYW1wbGVzID0gcmVzdC5zYW1wbGVzLCAuZXh0cmEgPSB0cnVlIH0pID09IDYpO1xuICAgIG1hdGNoIChyZXN0LnNhbXBsZXMpIHtcbiAgICAgICAgW2ZpcnN0LCBzZWNvbmQsIHRoaXJkXSA9PiBhc3NlcnQoZmlyc3QgKyBzZWNvbmQgKyB0aGlyZCA9PSA2KSxcbiAgICB9XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9yZWNvcmRzL3JlbGVhc2VfbWF0cml4X2FycmF5X3BhdHRlcm5fY2FsbGJhY2subXRsIiwibmFtZSI6InJlbGVhc2VfbWF0cml4X2FycmF5X3BhdHRlcm5fY2FsbGJhY2subXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjIiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJzdGFnZTNfbmVnXzA3X3NpemVkX2FycmF5X25fbWlzbWF0Y2gubXRsIiwic291cmNlIjoiLy8gW2V4cHI7IE5dIHdpdGggYW5ub3RhdGlvbiBbVDsgTV0gd2hlcmUgTiBcdTIyNjAgTSBtdXN0IGJlIHJlamVjdGVkLlxubGV0IHg6IFtpNjQ7IDNdIDo9IFswOyA0XTsgIC8vIEVSUk9SW1QwMDAxXVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvdHlwZXMvc3RhZ2UzX25lZ18wN19zaXplZF9hcnJheV9uX21pc21hdGNoLm10bCIsIm5hbWUiOiJzdGFnZTNfbmVnXzA3X3NpemVkX2FycmF5X25fbWlzbWF0Y2gubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjIiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJzdGFnZTNfbmVnXzA4X3NpemVkX2FycmF5X2VsZW1fbWlzbWF0Y2gubXRsIiwic291cmNlIjoiLy8gRWxlbWVudCB0eXBlIG1pc21hdGNoIGluIHJlcGVhdCBjb25zdHJ1Y3Rpb246IFtib29sZWFuOyAzXSBjYW5ub3Qgc2F0aXNmeSBbaTY0OyAzXS5cbmxldCB4OiBbaTY0OyAzXSA6PSBbdHJ1ZTsgM107ICAvLyBFUlJPUltUMDAwMV1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL3R5cGVzL3N0YWdlM19uZWdfMDhfc2l6ZWRfYXJyYXlfZWxlbV9taXNtYXRjaC5tdGwiLCJuYW1lIjoic3RhZ2UzX25lZ18wOF9zaXplZF9hcnJheV9lbGVtX21pc21hdGNoLm10bCJ9"></details>
</details>
<p class="rigor-backlink"><em>Not run yet</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InN0YWdlM18wNF9zaXplZF9hcnJheXMubXRsIiwic291cmNlIjoiLy8gU3RhZ2UgMzogZml4ZWQtc2l6ZSBhcnJheSB0eXBlIFtUOyBOXVxuLy9cbi8vIFtleHByOyBOXSAgY29uc3RydWN0cyBhIFNpemVkQXJyYXkuXG4vLyBbVDsgTl0gICAgIGlzIHRoZSB0eXBlIGFubm90YXRpb24gc3ludGF4LlxuLy8gW1Q7IE5dIGNvZXJjZXMgdG8gW1RdIChvbmUtZGlyZWN0aW9uYWwpLlxuLy8gSW5kZXhpbmcgW1Q7IE5dIHlpZWxkcyBULlxuLy8gZm9yLWluIG92ZXIgW1Q7IE5dIHlpZWxkcyBULlxuLy8gUGF0dGVybiBbYSwgYiwgY10gbWF0Y2hlcyBbVDsgM10gZXhhY3RseS5cbi8vIFBhdHRlcm4gW2hlYWQsIC4ucmVzdF0gbWF0Y2hlcyBhbnkgYXJyYXkuXG5cbmZ1biBzdW0zKHhzOiBbaTY0OyAzXSkgLT4gaTY0IHtcbiAgICB4c1swXSArIHhzWzFdICsgeHNbMl1cbn1cblxubGV0IHplcm9zOiBbaTY0OyAzXSA6PSBbMDsgM107XG5sZXQgb25lczogIFtpNjQ7IDNdIDo9IFsxLCAyLCAzXTtcbmxldCByZXN1bHQ6IGk2NCA6PSBzdW0zKG9uZXMpO1xuXG4vLyBDb2VyY2lvbjogW1Q7IE5dIGNvZXJjZXMgdG8gW1RdIHdoZW4gcGFzc2VkIGFzIFtUXSBhcmd1bWVudC5cbmZ1biBmaXJzdCh4czogW2k2NF0pIC0+IGk2NCB7IHhzWzBdIH1cbmxldCBjb2VyY2VkOiBpNjQgOj0gZmlyc3QoemVyb3MpO1xuXG4vLyBGb3ItaW4gb3ZlciBzaXplZCBhcnJheS5cbmZ1biB0b3RhbCh4czogW2k2NDsgM10pIC0+IGk2NCB7XG4gICAgdmFyIGFjYyA6PSAwO1xuICAgIGZvciAoeCBpbiB4cykge1xuICAgICAgICBhY2MgKz0geDtcbiAgICB9XG4gICAgYWNjXG59XG5cbi8vIGxlbigpIGlzIGF2YWlsYWJsZSBvbiBzaXplZCBhcnJheXMuXG5mdW4gc2l6ZWRfbGVuKHhzOiBbaTY0OyAzXSkgLT4gaTY0IHsgeHMubGVuKCkgfVxubGV0IF9uOiBpNjQgOj0gc2l6ZWRfbGVuKG9uZXMpO1xuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvdHlwZXMvc3RhZ2UzXzA0X3NpemVkX2FycmF5cy5tdGwiLCJuYW1lIjoic3RhZ2UzXzA0X3NpemVkX2FycmF5cy5tdGwifQ=="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.fixed-size-arrays.legality-5}

A fixed-size array type `[T; N]` is valid as a struct field type.

<!-- rfc.py:last_reviewed 3d9013f1b03e7f71531bb48fbc486ac02e52b015 text=e770533673b4 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0053](../../../rfcs/4-implemented/rfc-0053-fixed-size-arrays.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6IjQ1X2x2YWx1ZV9wYXRocy5tdGwiLCJzb3VyY2UiOiIvLyBSZWdyZXNzaW9uOiBmaWVsZCBhbmQgaW5kZXggYXNzaWdubWVudCBtdXN0IHdvcmsgd2l0aCBjaGFpbmVkIGZpZWxkIGFjY2Vzcyxcbi8vIG5vdCBqdXN0IGJhcmUgaWRlbnRpZmllcnMgKCMxMTApLlxuXG5mdW4gbWFpbigpIHtcbiAgICAvLyBTdHJ1Y3QgZGVjbGFyYXRpb25zIGluc2lkZSBmdW5jdGlvbiBib2RpZXMgKCMxMjUpLlxuICAgIHN0cnVjdCBQb2ludCAgICAgeyB4OiBpNjQsIHk6IGk2NCB9XG4gICAgc3RydWN0IExpbmUgICAgICB7IHN0YXJ0OiBQb2ludCwgZW5kOiBQb2ludCB9XG4gICAgc3RydWN0IENvbnRhaW5lciB7IGl0ZW1zOiBbaTY0OyAzXSB9XG5cbiAgICAvLyBDaGFpbmVkIGZpZWxkIGFzc2lnbm1lbnQ6IGEuYi5jID0gdmFsICgjMTEwKVxuICAgIHZhciBsbiA6PSBMaW5lKHN0YXJ0ID0gUG9pbnQoeCA9IDAsIHkgPSAwKSwgZW5kID0gUG9pbnQoeCA9IDEwLCB5ID0gMTApKTtcbiAgICBsbi5zdGFydC54ID0gNTtcbiAgICBsbi5zdGFydC55ID0gNztcbiAgICBsbi5lbmQueCAgID0gMjA7XG4gICAgYXNzZXJ0KGxuLnN0YXJ0LnggPT0gNSk7XG4gICAgYXNzZXJ0KGxuLnN0YXJ0LnkgPT0gNyk7XG4gICAgYXNzZXJ0KGxuLmVuZC54ICAgPT0gMjApO1xuICAgIGFzc2VydChsbi5lbmQueSAgID09IDEwKTsgIC8vIHVuY2hhbmdlZFxuXG4gICAgLy8gSW5kZXggYXNzaWdubWVudCB2aWEgYSBmaWVsZC1hY2Nlc3MgcmVjZWl2ZXI6IGEuZmllbGRbaV0gPSB2YWwgKCMxMTApXG4gICAgdmFyIGMgOj0gQ29udGFpbmVyKGl0ZW1zID0gWzEsIDIsIDNdKTtcbiAgICBjLml0ZW1zWzFdID0gOTk7XG4gICAgYXNzZXJ0KGMuaXRlbXNbMV0gPT0gOTkpO1xuICAgIGFzc2VydChjLml0ZW1zWzBdID09IDEpOyAgIC8vIHVuY2hhbmdlZFxufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3Ivc3RydWN0cy80NV9sdmFsdWVfcGF0aHMubXRsIiwibmFtZSI6IjQ1X2x2YWx1ZV9wYXRocy5tdGwifQ=="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.fixed-size-arrays.legality-6}

A fixed-size array may have another fixed-size array as its element type, such as
`[[i64; 2]; 2]`.

<!-- rfc.py:last_reviewed e7d2c1d4 text=37d99b223e51 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0053](../../../rfcs/4-implemented/rfc-0053-fixed-size-arrays.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6ImZpeGVkX2FycmF5X25lc3RlZC5tdGwiLCJzb3VyY2UiOiJmdW4gbWFpbigpIHtcbiAgICBsZXQgbWF0cml4OiBbW2k2NDsgMl07IDJdIDo9IFtbMSwgMl0sIFszLCA0XV07XG4gICAgYXNzZXJ0KG1hdHJpeFswXVsxXSA9PSAyKTtcbiAgICBhc3NlcnQobWF0cml4WzFdWzBdID09IDMpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvdHlwZXMvZml4ZWRfYXJyYXlfbmVzdGVkLm10bCIsIm5hbWUiOiJmaXhlZF9hcnJheV9uZXN0ZWQubXRsIn0="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.fixed-size-arrays.legality-7}

An exact array pattern for a `[T; N]` value must have a compatible element count; a
different exact count is rejected.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 text=bcc731d96e07 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0053](../../../rfcs/4-implemented/rfc-0053-fixed-size-arrays.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (3)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6IjEyX3NpemVkX2FycmF5Lm10bCIsInNvdXJjZSI6ImZ1biBtYWluKCkge1xuICAgIC8vIFJlcGVhdCBjb25zdHJ1Y3Rpb246IFtleHByOyBOXS5cbiAgICBsZXQgemVyb3MgOj0gWzA7IDNdO1xuICAgIGFzc2VydCh6ZXJvc1swXSA9PSAwKTtcbiAgICBhc3NlcnQoemVyb3NbMV0gPT0gMCk7XG4gICAgYXNzZXJ0KHplcm9zWzJdID09IDApO1xuXG4gICAgLy8gTGl0ZXJhbCBjb25zdHJ1Y3Rpb24gdHlwZWQgYXMgW1Q7IE5dLlxuICAgIGxldCBvbmVzOiBbaTY0OyAzXSA6PSBbMSwgMiwgM107XG4gICAgYXNzZXJ0KG9uZXNbMF0gPT0gMSk7XG4gICAgYXNzZXJ0KG9uZXNbMV0gPT0gMik7XG4gICAgYXNzZXJ0KG9uZXNbMl0gPT0gMyk7XG5cbiAgICAvLyBJbmRleGluZy5cbiAgICBsZXQgYXJyOiBbaTY0OyA0XSA6PSBbMTAsIDIwLCAzMCwgNDBdO1xuICAgIGFzc2VydChhcnJbMF0gPT0gMTApO1xuICAgIGFzc2VydChhcnJbM10gPT0gNDApO1xuXG4gICAgLy8gRm9yLWluIGl0ZXJhdGlvbi5cbiAgICB2YXIgc3VtIDo9IDA7XG4gICAgZm9yICh4IGluIFsxOyA0XSkge1xuICAgICAgICBzdW0gKz0geDtcbiAgICB9XG4gICAgYXNzZXJ0KHN1bSA9PSA0KTtcblxuICAgIC8vIEFycmF5IHBhdHRlcm4gXHUyMDE0IGV4YWN0IG1hdGNoIChzaXplZCBhcnJheSBzY3J1dGluZWUpLlxuICAgIGxldCBzaXplZDogW2k2NDsgM10gOj0gWzEsIDIsIDNdO1xuICAgIGxldCBnb3QgOj0gbWF0Y2ggKHNpemVkKSB7XG4gICAgICAgIFthLCBiLCBjXSA9PiBhICsgYiArIGMsXG4gICAgfTtcbiAgICBhc3NlcnQoZ290ID09IDYpO1xuXG4gICAgLy8gQXJyYXkgcGF0dGVybiBcdTIwMTQgcmVzdCBiaW5kaW5nICh3b3JrcyBvbiBhbnkgYXJyYXkpLlxuICAgIGxldCBhcnIyOiBbaTY0OyA0XSA6PSBbMTAsIDIwLCAzMCwgNDBdO1xuICAgIGxldCB0YWlsX3N1bSA6PSBtYXRjaCAoYXJyMikge1xuICAgICAgICBbX2hlYWQsIC4ucmVzdF0gPT4gcmVzdFswXSArIHJlc3RbMV0gKyByZXN0WzJdLFxuICAgIH07XG4gICAgYXNzZXJ0KHRhaWxfc3VtID09IDkwKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL3R5cGVzLzEyX3NpemVkX2FycmF5Lm10bCIsIm5hbWUiOiIxMl9zaXplZF9hcnJheS5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6IjEzX3NpemVkX2FycmF5X2V4dGVuZGVkLm10bCIsInNvdXJjZSI6ImZ1biBtYWluKCkge1xuICAgIC8vIEVtcHR5IHNpemVkIGFycmF5IFtUOyAwXSBcdTIwMTQgbGVuKCkgcmV0dXJucyAwLlxuICAgIGxldCBlbXB0eTogW2k2NDsgMF0gOj0gWzA7IDBdO1xuICAgIGFzc2VydChlbXB0eS5sZW4oKSA9PSAwKTtcblxuICAgIC8vIFNpbmdsZS1lbGVtZW50IHNpemVkIGFycmF5LlxuICAgIGxldCBzaW5nbGU6IFtpNjQ7IDFdIDo9IFs0Ml07XG4gICAgYXNzZXJ0KHNpbmdsZVswXSA9PSA0Mik7XG5cbiAgICAvLyBSZXBlYXQgd2l0aCBhIG5vbi10cml2aWFsIGV4cHJlc3Npb24uXG4gICAgbGV0IGNvbXB1dGVkOiBbaTY0OyAzXSA6PSBbMiArIDM7IDNdO1xuICAgIGFzc2VydChjb21wdXRlZFswXSA9PSA1KTtcbiAgICBhc3NlcnQoY29tcHV0ZWRbMV0gPT0gNSk7XG4gICAgYXNzZXJ0KGNvbXB1dGVkWzJdID09IDUpO1xuXG4gICAgLy8gTXV0YXRpb24gb2YgYSBzaXplZCBhcnJheSBlbGVtZW50LlxuICAgIHZhciBhcnI6IFtpNjQ7IDNdIDo9IFsxLCAyLCAzXTtcbiAgICBhcnJbMV0gPSA5OTtcbiAgICBhc3NlcnQoYXJyWzBdID09IDEpO1xuICAgIGFzc2VydChhcnJbMV0gPT0gOTkpO1xuICAgIGFzc2VydChhcnJbMl0gPT0gMyk7XG5cbiAgICAvLyBDb2VyY2lvbjogW1Q7IE5dIGl0ZXJhdGVzIHZpYSBmb3ItaW4gKHNhbWUgYXMgW1RdKS5cbiAgICBsZXQgc2l6ZWQ6IFtpNjQ7IDRdIDo9IFsxMCwgMjAsIDMwLCA0MF07XG4gICAgdmFyIGR5bl9zdW0gOj0gMDtcbiAgICBmb3IgKHggaW4gc2l6ZWQpIHtcbiAgICAgICAgZHluX3N1bSArPSB4O1xuICAgIH1cbiAgICBhc3NlcnQoZHluX3N1bSA9PSAxMDApO1xuXG4gICAgLy8gUGF0dGVybjogLi5yZXN0IGlzIGVtcHR5IHdoZW4gb25seSBvbmUgZWxlbWVudCBpbiB0aGUgc2l6ZWQgYXJyYXkuXG4gICAgbGV0IGFycjE6IFtpNjQ7IDFdIDo9IFs0Ml07XG4gICAgbGV0IHJlc3RfZW1wdHkgOj0gbWF0Y2ggKGFycjEpIHtcbiAgICAgICAgW2hlYWQsIC4ucmVzdF0gPT4ge1xuICAgICAgICAgICAgdmFyIGNudCA6PSAwO1xuICAgICAgICAgICAgZm9yIChfIGluIHJlc3QpIHsgY250ICs9IDE7IH1cbiAgICAgICAgICAgIGhlYWQgKyBjbnRcbiAgICAgICAgfSxcbiAgICB9O1xuICAgIGFzc2VydChyZXN0X2VtcHR5ID09IDQyKTtcblxuICAgIC8vIFBhdHRlcm46IC4ucmVzdCBjb2xsZWN0cyByZW1haW5pbmcgZWxlbWVudHMuXG4gICAgbGV0IGFycjI6IFtpNjQ7IDRdIDo9IFsxLCAyLCAzLCA0XTtcbiAgICBsZXQgcmVzdF9zdW0gOj0gbWF0Y2ggKGFycjIpIHtcbiAgICAgICAgW19hLCBfYiwgLi5yZXN0XSA9PiByZXN0WzBdICsgcmVzdFsxXSxcbiAgICB9O1xuICAgIGFzc2VydChyZXN0X3N1bSA9PSA3KTtcblxuICAgIC8vIEV4YWN0LWNvdW50IHBhdHRlcm46IGVsZW1lbnQgYmluZGluZ3MgYXJlIGNvcnJlY3QuXG4gICAgbGV0IGNvb3JkczogW2k2NDsgM10gOj0gWzMsIDQsIDBdO1xuICAgIGxldCBkaXN0X3NxIDo9IG1hdGNoIChjb29yZHMpIHtcbiAgICAgICAgW3gsIHksIF96XSA9PiB4ICogeCArIHkgKiB5LFxuICAgIH07XG4gICAgYXNzZXJ0KGRpc3Rfc3EgPT0gMjUpO1xuXG4gICAgLy8gZm9yLWluIG92ZXIgYSByZXBlYXQtY29uc3RydWN0ZWQgc2l6ZWQgYXJyYXkuXG4gICAgdmFyIHRvdGFsIDo9IDA7XG4gICAgZm9yICh2IGluIFs3OyA1XSkge1xuICAgICAgICB0b3RhbCArPSB2O1xuICAgIH1cbiAgICBhc3NlcnQodG90YWwgPT0gMzUpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvdHlwZXMvMTNfc2l6ZWRfYXJyYXlfZXh0ZW5kZWQubXRsIiwibmFtZSI6IjEzX3NpemVkX2FycmF5X2V4dGVuZGVkLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDA4IiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjUiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJzdGFnZTNfbmVnXzA5X3NpemVkX2FycmF5X3BhdHRlcm5fdW5kZXJjb3VudC5tdGwiLCJzb3VyY2UiOiIvLyBFeGFjdC1jb3VudCBwYXR0ZXJuIFthLCBiXSBvbiBhIFtpNjQ7IDNdIHNjcnV0aW5lZSBoYXMgdGhlIHdyb25nIGVsZW1lbnQgY291bnQuXG4vLyBUaGUgY29uc3RyYWludCBbaTY0OyAzXSB+IFtpNjQ7IDJdIGZhaWxzLCBsZWF2aW5nIHRoZSBtYXRjaCBub24tZXhoYXVzdGl2ZS5cbmZ1biBtYWluKCkge1xuICAgIGxldCBzaXplZDogW2k2NDsgM10gOj0gWzEsIDIsIDNdO1xuICAgIGxldCBfIDo9IG1hdGNoIChzaXplZCkgeyBbYSwgYl0gPT4gYSArIGIsIH07ICAvLyBFUlJPUltUMDAwOF1cbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL3R5cGVzL3N0YWdlM19uZWdfMDlfc2l6ZWRfYXJyYXlfcGF0dGVybl91bmRlcmNvdW50Lm10bCIsIm5hbWUiOiJzdGFnZTNfbmVnXzA5X3NpemVkX2FycmF5X3BhdHRlcm5fdW5kZXJjb3VudC5tdGwifQ=="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.fixed-size-arrays.legality-8}

The length in `[T; N]` is a constant expression, not a named generic type parameter or a
run-time expression.

<!-- rfc.py:last_reviewed e7d2c1d4 text=5b3ef2cdc3e6 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0053](../../../rfcs/4-implemented/rfc-0053-fixed-size-arrays.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoicGFyc2VfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJuZWdfc2l6ZWRfYXJyYXlfbmFtZWRfbGVuZ3RoLm10bCIsInNvdXJjZSI6ImxldCB2YWx1ZXM6IFtpNjQ7IE5dID0gWzEsIDJdO1xuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9wYXJzaW5nL25lZ19zaXplZF9hcnJheV9uYW1lZF9sZW5ndGgubXRsIiwibmFtZSI6Im5lZ19zaXplZF9hcnJheV9uYW1lZF9sZW5ndGgubXRsIn0="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.fixed-size-arrays.legality-9}

Every literal index into `[T; 0]` is statically rejected because it is out of bounds.

<!-- rfc.py:last_reviewed e7d2c1d4 text=5ca5fd9938d4 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0053](../../../rfcs/4-implemented/rfc-0053-fixed-size-arrays.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjQiLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJzdGFnZTNfbmVnXzExX3NpemVkX2FycmF5X3plcm9fbGl0ZXJhbF9pbmRleC5tdGwiLCJzb3VyY2UiOiIvLyBFdmVyeSBsaXRlcmFsIGluZGV4IGlzIG91dCBvZiBib3VuZHMgZm9yIGFuIGVtcHR5IGZpeGVkLXNpemUgYXJyYXkuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgZW1wdHk6IFtpNjQ7IDBdIDo9IFtdO1xuICAgIGxldCB4IDo9IGVtcHR5WzBdOyAgLy8gRVJST1JbVDAwMDFdXG4gICAgcHJpbnRsbih4LnRvX3N0cmluZygpKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL3R5cGVzL3N0YWdlM19uZWdfMTFfc2l6ZWRfYXJyYXlfemVyb19saXRlcmFsX2luZGV4Lm10bCIsIm5hbWUiOiJzdGFnZTNfbmVnXzExX3NpemVkX2FycmF5X3plcm9fbGl0ZXJhbF9pbmRleC5tdGwifQ=="></details>
<!-- rfc.py:fixtures:end -->

</details>

## Length parameters

> **Pending** metel-core#2608 length parameters, `Array<T, N>` and the owned-array loop are not yet implemented.

A generic parameter list may declare a [length parameter](#spec.types.length-parameters.legality-1),
`comptime N: u64`, on a `fun`, `struct`, `enum`, `extend` or `type` declaration or a method. `N` stands for a `u64`
known at compile time. [It is written bare](#spec.types.length-parameters.legality-2) as an array length, a repeat
count and a type argument (`[T; N]`, `[x; N]`, `Ring<T, N>`), and read as a `u64` value. A length that computes from
a parameter, `[T; N + 1]`, is an error. The productions this chapter adds to the grammar are:

```text
GenericParam      → "comptime" IDENTIFIER ":" Type     // a further alternative
BracketArrayType  → "[" Type ( ";" Expression )? "]"   // INT becomes Expression
RepeatArray       → "[" Expression ";" Expression "]"
TypeArg           → RowArg | Type | Expression          // TypeArgs lists TypeArg; resolved by the parameter's kind
```

[An argument is a literal, a closed constant expression or a length parameter of the caller written
bare](#spec.types.length-parameters.legality-3). It is inferred where `N` stands bare in a parameter's type or from
an expected result type that gives the length, or given with a full-list [turbofish](../functions/calls.md#turbofish).
In `< >`, an argument that is not a literal or a path is parenthesized, `Ring<u8, (2 * WIDTH)>`. [A generic function
used as a value, a closure and a local function](#spec.types.length-parameters.legality-8) treat a length parameter
as they treat a type parameter.

<!-- doc-example: skip reason="pending: metel-core#2608 length parameters are not yet implemented" -->
```metel
fun reverse<T: Copy, comptime N: u64>(arr: [T; N]) -> [T; N] {   // N: inferred from `arr`
    var out := arr;
    var i: u64 := 0;
    while (i < N) { out[i] = arr[N - 1 - i]; i += 1; }
    out
}

struct Ring<T, comptime N: u64> { items: [Option<T>; N], head: u64 }

extend<T, comptime N: u64> Ring<T, N> {
    fun capacity(&self) -> u64 { N }
}

fun zeros<comptime N: u64>() -> [u8; N] { [0u8; N] }

fun main() {
    let a := reverse([1, 2, 3]);                                 // [i64; 3]
    let r: Ring<u8, 16> := Ring(items = [None; 16], head = 0);
    let z := zeros::<4>();                                       // [u8; 4]
    let w: [u8; 2] := zeros();                                   // N = 2, from the expected type
}
```

[A declaration with a length parameter is checked once](#spec.types.length-parameters.legality-5), for every length:
`[T; N]` is not `[T; 3]` in its body, a repeat over `N` needs `Copy`, an index is checked at run time, and an array
pattern against a parameter length is an error. [Each length gives an
instantiation](#spec.types.length-parameters.dynamics-1), which keeps what checking chose.

[`[T; N]` is shorthand for `Array<T, N>`](#spec.types.length-parameters.legality-7), the lang item `array`, whose
declaration grants `Copy` and `Clone` when `T` has them. [A loop over an owned array is built
in](#spec.types.length-parameters.dynamics-2): the loop owns the array and a cursor.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.length-parameters.legality-1}

`comptime N: u64` is a length parameter, in any position of the generic list of a `fun`, `struct`, `enum`, `extend` or
`type` declaration or of a method. Its type is `u64`; any other type is an error, and so is a length parameter in any
other generic list, an `aspect`'s included. `N` is in scope where the declaration's type parameters are, in the value
namespace, and a length parameter and a type parameter of one list do not share a name.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2608" reason="Length parameters are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0312](../../../rfcs/3-integrated/rfc-0312-compile-time-length-parameters.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2608: Length parameters are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.length-parameters.legality-2}

A length parameter written bare is an array length, a repeat count, a generic argument of a nominal type, and an
expression of type `u64` that is a value, not a place. After name resolution, every length in a type, every repeat
count and every length argument, written or inferred, is a closed `u64` constant expression or a single length
parameter; anything that computes from a parameter is an error. The rule is checked on each argument before a type
alias is expanded, and takes precedence over the expansion order of
[type-aliases.legality-1](../declarations/type-aliases.md#spec.declarations.type-aliases.legality-1): with
`type Ignore<comptime K: u64> := u8;`, `Ignore<(N + 1)>` is an error although the alias erases `K`. Where [legality-3](#spec.types.fixed-size-arrays.legality-3),
[legality-8](#spec.types.fixed-size-arrays.legality-8) and [legality-10](#spec.types.fixed-size-arrays.legality-10)
require a constant expression as a length or count, a length parameter is admitted, and this rule takes precedence.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2608" reason="Length parameters are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0312](../../../rfcs/3-integrated/rfc-0312-compile-time-length-parameters.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2608: Length parameters are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.length-parameters.legality-3}

A length argument is an integer literal, a closed constant expression or a bare length parameter of the caller,
type-checked against `u64`; a run-time value is an error naming the parameter. A call or construction infers `N` by
unification, from a parameter's type where `N` stands bare and from an expected result type that gives the length;
an expected type that only unsizes gives none. A turbofish gives the full list of the callee's own generic
parameters, types and lengths, in declaration order. In `< >`, an argument that parses as both a type and an
expression keeps both readings until the parameter it fills is known, and an expression that is not a literal or a
path is parenthesized. A caller's own length parameter passed bare is that rigid parameter, and the callee's
parameters are fresh at each call. A length argument that is not a `u64` is `T0001`; a turbofish shorter than the
full list is [turbofish.legality-1](../functions/calls.md#spec.functions.turbofish.legality-1)'s arity error; a
length parameter that neither the arguments, the expected type nor a turbofish determines is an error naming it.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2608" reason="Length parameters are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0312](../../../rfcs/3-integrated/rfc-0312-compile-time-length-parameters.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2608: Length parameters are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.length-parameters.legality-4}

Each length parameter of an `extend` block is determined by the target or the implemented aspect's arguments, after
alias expansion, as each type parameter is
([implementing-an-aspect.legality-18](../declarations/aspects/implementing-an-aspect.md#spec.declarations.aspects.implementing-an-aspect.legality-18)).
The receiver fixes the block's parameters, and a turbofish on a method call gives only the method's own.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2608" reason="Length parameters are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2608: Length parameters are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.length-parameters.legality-5}

A declaration with a length parameter is checked once, with the parameter an unknown `u64`. In its body, `[T; N]` is
the same type as `[T; M]` only when `N` and `M` are the same parameter, and never the same as a type with a known
length. Arithmetic on `N`, such as `N - 1`, is ordinary `u64` arithmetic evaluated at run time. A repeat array over a parameter count needs a `Copy` element. A literal index into a `[T; N]` is checked at
run time; [legality-9](#spec.types.fixed-size-arrays.legality-9) applies to a known zero length, through either
spelling. An array literal is a `[T; N]` only when its element count is that `N`. An array pattern against a `[T; N]`
with a parameter length, after references are peeled and aliases expanded, is an error; the diagnostic suggests
testing `N == 0`, `get` or a loop over a borrow of the array.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2608" reason="Length parameters are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0312](../../../rfcs/3-integrated/rfc-0312-compile-time-length-parameters.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2608: Length parameters are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.length-parameters.legality-6}

For overlap, a length parameter unifies with every length, and an implementation's target and its aspect's arguments
are matched in one substitution. With a length unknown, neither a bound nor its negation holds unless it holds for
every length. A method with its own length parameter is a generic method and is left out of an object's
methods.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2608" reason="Length parameters are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0312](../../../rfcs/3-integrated/rfc-0312-compile-time-length-parameters.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2608: Length parameters are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.length-parameters.legality-7}

`[T; N]` is shorthand for `Array<T, N>`, the type declared with the lang key `array`, and an implementation written
for either spelling is one implementation. The keyed declaration has exactly one type binder followed by one
length binder of type `u64`, no ordinary fields, and exactly the derive entries `Clone(_T), Copy(_T)`; length
binders are compared with the reference declaration by position and type, and this takes precedence over the
`..` of the key legend and over [lang-items.legality-4](../attributes/lang-items.md#spec.attributes.lang-items.legality-4); its storage is `N` elements in index order, inline, with no
header. An `Array` value is made only by an array literal, a repeat array or a conversion that produces one;
constructing it as a struct, projecting a field of it and matching it with a struct pattern are errors, through
either spelling and through aliases. It is `Copy` when `T` is and `Clone`, element by element in index order, when
`T` is `Clone`, for every length; this replaces arrays in the compiler's grant of
[clone.legality-2](../ownership/clone.md#spec.ownership.clone.legality-2). `[T; N]` does not implement
`Iterable<T>`; a loop over an owned array is [built in](#spec.types.length-parameters.dynamics-2), and this takes
precedence over [iterable-t.legality-1](../runtime.md#spec.runtime.built-in-aspects.iterable-t.legality-1) and
the for-in chapter.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2608" reason="Array<T, N> is not yet a lang item." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0312](../../../rfcs/3-integrated/rfc-0312-compile-time-length-parameters.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2608: Array<T, N> is not yet a lang item._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.length-parameters.legality-8}

A generic function with a length parameter used as a value is instantiated where it is used, as for type
parameters ([first-class-functions.legality-2](../functions/first-class-functions.md#spec.functions.first-class-functions.legality-2)):
an expected function type whose result is `[u8; 4]` fixes `N = 4` for `zeros`, and an expected type that gives no
length leaves `N` undetermined, which is an error. A closure reads an enclosing length parameter as a constant and
does not capture it. A local named function sees enclosing length parameters as
[local-functions.legality-1](../functions/declarations.md#spec.functions.local-functions.legality-1) says it sees type
parameters, and otherwise declares its own.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2608" reason="Length parameters are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2608: Length parameters are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.types.length-parameters.dynamics-1}

Each distinct length gives a distinct instantiation. The implementations, method candidates and index outputs
selected when the body was checked are the ones every instantiation uses; nothing is looked up again with the
concrete length. A length parameter has no run-time representation, and each instantiation reads its argument as a
constant.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2608" reason="Length parameters are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0312](../../../rfcs/3-integrated/rfc-0312-compile-time-length-parameters.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2608: Length parameters are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.types.length-parameters.dynamics-2}

A `for` loop over an owned `[T; N]` owns the array and a cursor. Each step moves the next element into the binding;
leaving the loop early drops the elements it has not reached, in index order; with a length of zero the body does not
run.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2608" reason="The owned-array loop is not yet built in." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2608: The owned-array loop is not yet built in._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>
