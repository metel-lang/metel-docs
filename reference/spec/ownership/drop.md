---
sidebar_position: 5
---

# Drop

## `Deinit`

> **Limitation** LIMIT-EVALUATION-005

[`Deinit` gives a type destructor logic](#spec.ownership.drop.legality-1) that runs when a value goes out of scope:

```metel
struct Handle { fd: i64 }

extend Handle: Deinit {
    fun deinit(self) { close_fd(self.fd); }
}
```

`Deinit` is opt in. A type without a `Deinit` implementation is reclaimed by recursively dropping
its fields.

[`deinit` takes `self` by value](#spec.ownership.drop.legality-2): it owns the value it ends, may borrow
`self`, move fields out of it or take it apart, and the fields it does not take end after its body.
[It is never called by name](#spec.ownership.drop.legality-3): a value's ending calls it.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.drop.legality-1}

An `extend Type: Deinit` declaration gives its type `Deinit` status even when its `deinit` body is
empty; that status participates in ownership restrictions.

<!-- rfc.py:last_reviewed 89a03613716e8e4570ef99fe570681561682ba0b -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0071](../../../rfcs/3-integrated/rfc-0071-ownership-and-move-semantics.md), [rfc-0284](../../../rfcs/4-implemented/rfc-0284-deinit-renaming-drop-and-a-by-value-destructor.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDE5IiwiY29sIjpudWxsLCJjb250YWlucyI6ImJlbG9uZ3MgdG8gYSBgRGVpbml0YCB0eXBlIiwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoiMDNfcGFydGlhbF9tb3ZlX29mX2Ryb3BfdHlwZS5tdGwiLCJzb3VyY2UiOiJzdHJ1Y3QgSGFuZGxlIHtcbiAgICBuYW1lOiBTdHJpbmcsXG4gICAgZmQ6IGk2NCxcbn1cblxuZXh0ZW5kIEhhbmRsZTogRGVpbml0IHtcbiAgICBmdW4gZGVpbml0KHNlbGYpIHsgfVxufVxuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgaGFuZGxlIDo9IEhhbmRsZShuYW1lID0gXCJ4XCIsIGZkID0gMSk7XG4gICAgbGV0IG5hbWUgOj0gaGFuZGxlLm5hbWU7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9tb3ZlX2NoZWNrLzAzX3BhcnRpYWxfbW92ZV9vZl9kcm9wX3R5cGUubXRsIiwibmFtZSI6IjAzX3BhcnRpYWxfbW92ZV9vZl9kcm9wX3R5cGUubXRsIn0="></details>
<!-- rfc.py:fixtures:end -->

</details>

##### Legality Rule {#spec.ownership.drop.legality-2}

The method of `Deinit` is declared `fun deinit(self)`, taking its receiver by value as a mutable binding. In its body,
`self` and its fields may be borrowed, a field may be moved out, and `self` may be taken apart by a total destructuring
pattern, which needs every field to be visible. `self` may not be moved whole: it is not passed by value, returned,
stored or captured by value. The type's own `deinit` does not run again for that value, and the fields the body
has not moved out end after the body.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#261" reason="deinit is declared with a by-value receiver, but a non-empty deinit body is rejected until destructor invocation lands, so what a body may do with self cannot be observed." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#261: deinit is declared with a by-value receiver, but a non-empty deinit body is rejected until destructor invocation lands, so what a body may do with self cannot be observed._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.drop.legality-3}

`deinit` is not callable. A method call `x.deinit()` and the aspect-qualified call `x.Deinit::deinit()` are errors.
A type path such as `Deinit::deinit` or `File::deinit` names no associated function, as for any method
([associated functions](../functions/declarations.md#spec.functions.associated-functions.legality-1)). A method named
`deinit` that is not the method of `Deinit` is an ordinary method.

<!-- rfc.py:last_reviewed 89a03613716e8e4570ef99fe570681561682ba0b -->

## `Copy` and `Deinit` are mutually exclusive

[A type may not implement both](#spec.ownership.copy-and-drop-are-mutually-exclusive.legality-1). A `Copy` value may be duplicated freely, so there is no single
point at which a destructor should run.

<details>
<summary>Formal rules</summary>

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0285](../../../rfcs/4-implemented/rfc-0285-deinit-without-an-object-safety-exception.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (3)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDUwIiwiY29sIjpudWxsLCJjb250YWlucyI6ImBkZWluaXRgIGNhbm5vdCBiZSBjYWxsZWQiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJuZWdfZGVpbml0X2lzX25vdF9jYWxsYWJsZV9vbl9pdHNfdHlwZS5tdGwiLCJzb3VyY2UiOiIvLyBtZXRlbC1jb3JlIzI0MTQ6IGBkZWluaXRgIGlzIG5ldmVyIGNhbGxlZCBieSBuYW1lOyBpdCBydW5zIHdoZW4gdGhlIHZhbHVlIGVuZHMuXG5zdHJ1Y3QgRmlsZSB7IGZkOiBpNjQgfVxuXG5leHRlbmQgRmlsZTogRGVpbml0IHsgZnVuIGRlaW5pdChzZWxmKSB7IH0gfVxuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgZiA6PSBGaWxlKGZkID0gMSk7XG4gICAgZi5kZWluaXQoKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL2FzcGVjdHMvbmVnX2RlaW5pdF9pc19ub3RfY2FsbGFibGVfb25faXRzX3R5cGUubXRsIiwibmFtZSI6Im5lZ19kZWluaXRfaXNfbm90X2NhbGxhYmxlX29uX2l0c190eXBlLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDUwIiwiY29sIjpudWxsLCJjb250YWlucyI6ImBkZWluaXRgIGNhbm5vdCBiZSBjYWxsZWQiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJuZWdfZGVpbml0X2lzX25vdF9jYWxsYWJsZV90aHJvdWdoX2FfYm91bmQubXRsIiwic291cmNlIjoiLy8gbWV0ZWwtY29yZSMyNDE0OiBhIGJvdW5kIGBUOiBEZWluaXRgIGRvZXMgbm90IG1ha2UgYGRlaW5pdGAgY2FsbGFibGUuXG5zdHJ1Y3QgRmlsZSB7IGZkOiBpNjQgfVxuXG5leHRlbmQgRmlsZTogRGVpbml0IHsgZnVuIGRlaW5pdChzZWxmKSB7IH0gfVxuXG5mdW4gZmluaXNoPFQ6IERlaW5pdD4odmFsdWU6IFQpIHtcbiAgICB2YWx1ZS5kZWluaXQoKTtcbn1cblxuZnVuIG1haW4oKSB7XG4gICAgZmluaXNoKEZpbGUoZmQgPSAxKSk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL3R5cGVjaGVja2luZy9hc3BlY3RzL25lZ19kZWluaXRfaXNfbm90X2NhbGxhYmxlX3Rocm91Z2hfYV9ib3VuZC5tdGwiLCJuYW1lIjoibmVnX2RlaW5pdF9pc19ub3RfY2FsbGFibGVfdGhyb3VnaF9hX2JvdW5kLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDUwIiwiY29sIjpudWxsLCJjb250YWlucyI6ImBkZWluaXRgIGNhbm5vdCBiZSBjYWxsZWQiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJuZWdfZGVpbml0X2lzX25vdF9jYWxsYWJsZV90aHJvdWdoX2FuX29iamVjdC5tdGwiLCJzb3VyY2UiOiIvLyBtZXRlbC1jb3JlIzI0MTQ6IGBkeW4gRGVpbml0YCBpcyBvYmplY3Qtc2FmZSAobWV0ZWwtY29yZSMyNDE4KSwgYW5kIGl0cyBgZGVpbml0YCBpcyBzdGlsbCBub3Rcbi8vIGNhbGxhYmxlIGJ5IG5hbWU6IGFuIG9iamVjdCdzIGVuZGluZyBydW5zIGl0Llxuc3RydWN0IEZpbGUgeyBmZDogaTY0IH1cblxuZXh0ZW5kIEZpbGU6IERlaW5pdCB7IGZ1biBkZWluaXQoc2VsZikgeyB9IH1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IGQ6IGR5biBEZWluaXQgOj0gRmlsZShmZCA9IDEpO1xuICAgIGQuZGVpbml0KCk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL3R5cGVjaGVja2luZy9hc3BlY3RzL25lZ19kZWluaXRfaXNfbm90X2NhbGxhYmxlX3Rocm91Z2hfYW5fb2JqZWN0Lm10bCIsIm5hbWUiOiJuZWdfZGVpbml0X2lzX25vdF9jYWxsYWJsZV90aHJvdWdoX2FuX29iamVjdC5tdGwifQ=="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.ownership.copy-and-drop-are-mutually-exclusive.legality-1}

No concrete type instantiation may implement both `Copy` and `Deinit`; overlapping conditional
implementations are rejected only when an instantiation would receive both aspects.

<!-- rfc.py:last_reviewed 89a03613716e8e4570ef99fe570681561682ba0b -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0071](../../../rfcs/3-integrated/rfc-0071-ownership-and-move-semantics.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle">
<summary>Tested by (4)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Ijk1X2NvcHlfYW5kX2Ryb3Bfbm9uX292ZXJsYXBwaW5nX2ltcGxzLm10bCIsInNvdXJjZSI6Ii8vIFJGQy0wMDcxIFx1MDBhNzQgZm9yYmlkcyBvbmUgKnR5cGUqIGhhdmluZyBib3RoIGBDb3B5YCBhbmQgYERlaW5pdGAuIEl0IGRvZXMgbm90XG4vLyBmb3JiaWQgYSBwcm9ncmFtIGZyb20gY29udGFpbmluZyBhbiBpbXBsIG9mIGVhY2gsIGFuZCB0aGUgY2hlY2sgYWRkZWQgZm9yXG4vLyBpc3N1ZSAjMzAyIGlzIGRlbGliZXJhdGVseSBwcmVjaXNlIGFib3V0IHRoZSBkaWZmZXJlbmNlIFx1MjAxNCBhbiBhcHByb3hpbWF0aW9uXG4vLyB0aGF0IHJlamVjdGVkIGFueSBgQ29weWAgaW1wbCBhbmQgYERlaW5pdGAgaW1wbCBzaGFyaW5nIGEgdGFyZ2V0IGNvbnN0cnVjdG9yXG4vLyB3b3VsZCByZWplY3QgYm90aCBoYWx2ZXMgb2YgdGhpcyBmaWxlLlxuLy9cbi8vIFR3byB3YXlzIHRoZSB0d28gaW1wbHMgY2FuIGNvZXhpc3Q6XG5cbnN0cnVjdCBEaXNqb2ludDxUPiBkZXJpdmVzIENsb25lKC4uKSwgQ29weSguLikge1xuICAgIHZhbDogVCxcbn1cblxuLy8gMS4gUHJvdmFibHkgZGlzam9pbnQgYm91bmRzLiBObyBgVGAgaXMgYm90aCBgQ29weWAgYW5kIGAhQ29weWAsIHNvIG5vXG4vLyAgICBpbnN0YW50aWF0aW9uIG9mIGBEaXNqb2ludDxUPmAgZXZlciBoYXMgYm90aCBhc3BlY3RzLlxuXG5leHRlbmQ8VDogIUNvcHk+IERpc2pvaW50PFQ+OiBEZWluaXQge1xuICAgIGZ1biBkZWluaXQoc2VsZikge31cbn1cblxuc3RydWN0IFJlYWNoPFQ+IGRlcml2ZXMgQ2xvbmUoLi4pLCBDb3B5KC4uKSB7XG4gICAgdmFsOiBULFxufVxuXG4vLyAyLiBBIGNvbmNyZXRlIHRhcmdldCBvdXRzaWRlIHRoZSBibGFua2V0J3MgcmVhY2guIGBTdHJpbmdgIGlzIG5vdCBgQ29weWAsXG4vLyAgICBzbyB0aGUgYmxhbmtldCBkb2VzIG5vdCBhcHBseSB0byBgUmVhY2g8U3RyaW5nPmAgYW5kIGl0IGlzIGZyZWUgdG9cbi8vICAgIGltcGxlbWVudCBgRGVpbml0YC4gV2l0aCBgaTY0YCBoZXJlIGluc3RlYWQgdGhpcyBpcyBhIFx1MDBhNzQgdmlvbGF0aW9uIFx1MjAxNFxuLy8gICAgc2VlIGB0eXBlY2hlY2tpbmcvc3RydWN0cy9zdGFnZTVfbmVnXzM1X2NvcHlfYmxhbmtldF9yZWFjaGVzX2Ryb3BfaW5zdGFudGlhdGlvbi5tdGxgLlxuXG5leHRlbmQgUmVhY2g8U3RyaW5nPjogRGVpbml0IHtcbiAgICBmdW4gZGVpbml0KHNlbGYpIHt9XG59XG5cbmZ1biBtYWluKCkge1xuICAgIGxldCBjb3B5YWJsZSA6PSBEaXNqb2ludCh2YWwgPSAxKTtcbiAgICBhc3NlcnQoY29weWFibGUudmFsID09IDEpO1xuXG4gICAgbGV0IGRyb3BwYWJsZSA6PSBEaXNqb2ludCh2YWwgPSBcIm93bmVkXCIpO1xuICAgIGFzc2VydCgoJmRyb3BwYWJsZS52YWwpLmxlbigpID09IDUpO1xuXG4gICAgbGV0IHJlYWNoZWQgOj0gUmVhY2godmFsID0gNyk7XG4gICAgYXNzZXJ0KHJlYWNoZWQudmFsID09IDcpO1xuXG4gICAgbGV0IHVucmVhY2hlZCA6PSBSZWFjaCh2YWwgPSBcIm91dHNpZGVcIik7XG4gICAgYXNzZXJ0KCgmdW5yZWFjaGVkLnZhbCkubGVuKCkgPT0gNyk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9zdHJ1Y3RzLzk1X2NvcHlfYW5kX2Ryb3Bfbm9uX292ZXJsYXBwaW5nX2ltcGxzLm10bCIsIm5hbWUiOiI5NV9jb3B5X2FuZF9kcm9wX25vbl9vdmVybGFwcGluZ19pbXBscy5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDE1IiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCBib3RoIGJlIGdyYW50ZWQgdG8gb25lIHR5cGUiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJjb3B5X2NsYXNzX2tleXdvcmRfZXhjbHVkZXNfZHJvcF90MDAxNS5tdGwiLCJzb3VyY2UiOiIvLyBSRkMtMDIwNiBzZWN0aW9uIDI6IGBhc3BlY3QgQ29weTogIURlaW5pdGAgZXhjbHVkZXMgdGhlIHBhaXIsIHNvIGEgYGNvcHkgc3RydWN0YCBjYW5ub3QgYWxzbyBiZSBgRGVpbml0YC5cbmNvcHkgc3RydWN0IEhhbmRsZSB7IGZkOiBpNjQgfVxuZXh0ZW5kIEhhbmRsZTogRGVpbml0IHsgZnVuIGRlaW5pdChzZWxmKSB7IH0gfSAvLyBFUlJPUltUMDAxNV1cblxuZnVuIG1haW4oKSB7fVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvYXNwZWN0cy9jb3B5X2NsYXNzX2tleXdvcmRfZXhjbHVkZXNfZHJvcF90MDAxNS5tdGwiLCJuYW1lIjoiY29weV9jbGFzc19rZXl3b3JkX2V4Y2x1ZGVzX2Ryb3BfdDAwMTUubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDE1IiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCBib3RoIGJlIGdyYW50ZWQgdG8gb25lIHR5cGUiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJzdGFnZTVfbmVnXzM0X2NvcHlfYW5kX2Ryb3Bfb3ZlcmxhcHBpbmdfY29uZGl0aW9uYWxfaW1wbHMubXRsIiwic291cmNlIjoiLy8gUkZDLTAwNzEgXHUwMGE3NCBhY3Jvc3MgdHdvICpjb25kaXRpb25hbCogaW1wbHMgKGlzc3VlICMzMDIpLlxuLy9cbi8vIE5laXRoZXIgaW1wbCB0YXJnZXQgaXMgY2xvc2VkLCBzbyB0aGUgZGVjbGFyYXRpb24tc2l0ZSBjaGVjayBpblxuLy8gYHR5cGVjaGVja2VyOjppbmZlcmVuY2VgIGNhbm5vdCBldmFsdWF0ZSBlaXRoZXIgb25lIFx1MjAxNCBpdCBpcyBgY29oZXJlbmNlYCdzXG4vLyBjcm9zcy1hc3BlY3Qgb3ZlcmxhcCBjaGVjayB0aGF0IHJlamVjdHMgdGhpcy4gVGhlIGJvdW5kcyBhcmUgbm90IGRpc2pvaW50OlxuLy8gYGk2NGAgaXMgYm90aCBgQ29weWAgYW5kIGBEaXNwbGF5YCwgc28gYE92ZXJsYXA8aTY0PmAgd291bGQgaGF2ZSBib3RoXG4vLyBhc3BlY3RzLCB3aGljaCBcdTAwYTc0IGZvcmJpZHMuXG5cbnN0cnVjdCBPdmVybGFwPFQ+IGRlcml2ZXMgQ2xvbmUoLi4pLCBDb3B5KC4uKSB7XG4gICAgdmFsOiBULFxufVxuXG5leHRlbmQ8VDogRGlzcGxheT4gT3ZlcmxhcDxUPjogRGVpbml0IHtcbiAgICBmdW4gZGVpbml0KHNlbGYpIHt9XG59XG5cbmZ1biBtYWluKCkge31cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL3N0cnVjdHMvc3RhZ2U1X25lZ18zNF9jb3B5X2FuZF9kcm9wX292ZXJsYXBwaW5nX2NvbmRpdGlvbmFsX2ltcGxzLm10bCIsIm5hbWUiOiJzdGFnZTVfbmVnXzM0X2NvcHlfYW5kX2Ryb3Bfb3ZlcmxhcHBpbmdfY29uZGl0aW9uYWxfaW1wbHMubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDE1IiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCBib3RoIGJlIGdyYW50ZWQgdG8gb25lIHR5cGUiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJzdGFnZTVfbmVnXzM1X2NvcHlfYmxhbmtldF9yZWFjaGVzX2Ryb3BfaW5zdGFudGlhdGlvbi5tdGwiLCJzb3VyY2UiOiIvLyBSRkMtMDA3MSBcdTAwYTc0IHdoZXJlIGEgYENvcHlgIGJsYW5rZXQgYW5kIGEgY29uY3JldGUgYERlaW5pdGAgaW1wbCBtZWV0IGF0IG9uZVxuLy8gaW5zdGFudGlhdGlvbiAoaXNzdWUgIzMwMikuXG4vL1xuLy8gYGk2NGAgaXMgYENvcHlgLCBzbyB0aGUgYmxhbmtldCByZWFjaGVzIGBSZWFjaDxpNjQ+YCBcdTIwMTQgdGhlIGV4YWN0IHR5cGUgdGhlXG4vLyBgRGVpbml0YCBpbXBsIHRhcmdldHMuIENvbnRyYXN0IHRoZSBhY2NlcHRlZCBjYXNlIGluXG4vLyBgZXZhbHVhdG9yL3N0cnVjdHMvOTVfY29weV9hbmRfZHJvcF9ub25fb3ZlcmxhcHBpbmdfaW1wbHMubXRsYCwgd2hpY2ggaXNcbi8vIHRoaXMgcHJvZ3JhbSB3aXRoIGBTdHJpbmdgIGluIHBsYWNlIG9mIGBpNjRgOiB0aGUgcmVqZWN0aW9uIHR1cm5zIG9uXG4vLyB3aGV0aGVyIHRoZSBjb25jcmV0ZSBhcmd1bWVudCBzYXRpc2ZpZXMgdGhlIGJsYW5rZXQncyBib3VuZCwgbm90IG9uIHRoZVxuLy8gdHdvIGltcGxzIG1lcmVseSBzaGFyaW5nIGEgdGFyZ2V0IGNvbnN0cnVjdG9yLlxuXG5zdHJ1Y3QgUmVhY2g8VD4gZGVyaXZlcyBDbG9uZSguLiksIENvcHkoLi4pIHtcbiAgICB2YWw6IFQsXG59XG5cbmV4dGVuZCBSZWFjaDxpNjQ+OiBEZWluaXQge1xuICAgIGZ1biBkZWluaXQoc2VsZikge31cbn1cblxuZnVuIG1haW4oKSB7fVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvc3RydWN0cy9zdGFnZTVfbmVnXzM1X2NvcHlfYmxhbmtldF9yZWFjaGVzX2Ryb3BfaW5zdGFudGlhdGlvbi5tdGwiLCJuYW1lIjoic3RhZ2U1X25lZ18zNV9jb3B5X2JsYW5rZXRfcmVhY2hlc19kcm9wX2luc3RhbnRpYXRpb24ubXRsIn0="></details>
</details>
<!-- rfc.py:fixtures:end -->

</details>

## Drop order

> **Limitation** LIMIT-EVALUATION-005

Within a scope, values are [dropped in **reverse declaration order**](#spec.ownership.drop-order.dynamics-1). A value that has been
moved out is not dropped where it was declared — the new owner drops it.

For a type with a `Deinit` implementation, [`deinit(self)` runs first, then the fields it did not
take are dropped recursively](#spec.ownership.drop-order.dynamics-2).

<details>
<summary>Formal rules</summary>

##### Dynamic Semantics {#spec.ownership.drop-order.dynamics-1}

When a scope ends, its still-owned values are dropped in reverse declaration order. A value
moved to another owner is dropped by that owner instead.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#261" reason="Destructor invocation and drop order are not implemented yet -- non-empty deinit bodies are intentionally rejected until they are. Verified directly: the interpreter has no drop-at-scope-end mechanism to observe order against." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#261: Destructor invocation and drop order are not implemented yet -- non-empty deinit bodies are intentionally rejected until they are. Verified directly: the interpreter has no drop-at-scope-end mechanism to observe order against._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.ownership.drop-order.dynamics-2}

Dropping a value with a `Deinit` implementation invokes `deinit(self)` before recursively dropping
the fields that its body did not move out.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#261" reason="Same root gap as drop-order.dynamics-1: destructor invocation is not implemented, so drop(self)-before-fields ordering cannot be observed." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#261: Same root gap as drop-order.dynamics-1: destructor invocation is not implemented, so drop(self)-before-fields ordering cannot be observed._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Explicit discard

> **Limitation** LIMIT-EVALUATION-005

[`discard(x)` consumes `x`, runs its destructor if it has one, and marks the binding moved](#spec.ownership.explicit-drop.dynamics-1). Using
`x` afterwards is [an error, exactly as after any other move](#spec.ownership.explicit-drop.legality-1).
`discard` is an ordinary standard-library function, `fun discard<T: Discard>(value: T)`, available without an import;
a program's own function of that name is found first, as for any standard-library name.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.ownership.explicit-drop.legality-1}

`discard` requires its argument's type to be `Discard`. After `discard(x)` consumes a non-`Copy` binding, that
binding may not be used again.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#261" reason="Explicit discard(x) is not implemented -- the standard library does not define discard yet (drop, its old spelling, was never a built-in: it produces a T0003 undefined-name error), so this use-after-discard rejection cannot be observed. It also depends on move tracking." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#261: Explicit discard(x) is not implemented -- the standard library does not define discard yet (drop, its old spelling, was never a built-in: it produces a T0003 undefined-name error), so this use-after-discard rejection cannot be observed. It also depends on move tracking._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.ownership.explicit-drop.dynamics-1}

`discard(x)` moves `x` into the call, and the value ends when `discard` returns, invoking its destructor when its
type implements `Deinit`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#261" reason="Same root gap as explicit-drop.legality-1: discard is not defined yet, so this dynamic-semantics claim cannot be exercised." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#261: Same root gap as explicit-drop.legality-1: discard is not defined yet, so this dynamic-semantics claim cannot be exercised._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>
