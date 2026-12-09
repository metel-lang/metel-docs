---
sidebar_position: 5
---

# Drop

## `Deinit`

> **Limitation** LIMIT-EVALUATION-005

> **Pending** metel-core#2414 the interpreter still spells the aspect `Drop`, its method `fun drop(&var self)` and the explicit ending `drop(x)`, and the examples on this page use that spelling.

[`Deinit` gives a type destructor logic](#spec.ownership.drop.legality-1) that runs when a value goes out of scope:

```metel
struct Handle { fd: i64 }

extend Handle: Drop {
    fun drop(&var self) { close_fd(self.fd); }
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

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0071](../../../rfcs/3-integrated/rfc-0071-ownership-and-move-semantics.md), [rfc-0284](../../../rfcs/3-integrated/rfc-0284-deinit-renaming-drop-and-a-by-value-destructor.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDE5IiwiY29sIjpudWxsLCJjb250YWlucyI6ImJlbG9uZ3MgdG8gYSBgRHJvcGAgdHlwZSIsImxpbmUiOm51bGwsInN0YXR1cyI6InR5cGVjaGVja19lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6IjAzX3BhcnRpYWxfbW92ZV9vZl9kcm9wX3R5cGUubXRsIiwic291cmNlIjoic3RydWN0IEhhbmRsZSB7XG4gICAgbmFtZTogU3RyaW5nLFxuICAgIGZkOiBpNjQsXG59XG5cbmV4dGVuZCBIYW5kbGU6IERyb3Age1xuICAgIGZ1biBkcm9wKCZ2YXIgc2VsZikgeyB9XG59XG5cbmZ1biBtYWluKCkge1xuICAgIGxldCBoYW5kbGUgOj0gSGFuZGxlKG5hbWUgPSBcInhcIiwgZmQgPSAxKTtcbiAgICBsZXQgbmFtZSA6PSBoYW5kbGUubmFtZTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL21vdmVfY2hlY2svMDNfcGFydGlhbF9tb3ZlX29mX2Ryb3BfdHlwZS5tdGwiLCJuYW1lIjoiMDNfcGFydGlhbF9tb3ZlX29mX2Ryb3BfdHlwZS5tdGwifQ=="></details>
<!-- rfc.py:fixtures:end -->

</details>

##### Legality Rule {#spec.ownership.drop.legality-2}

The method of `Deinit` is declared `fun deinit(self)`, taking its receiver by value as a mutable binding. In its body,
`self` and its fields may be borrowed, a field may be moved out, and `self` may be taken apart by a total destructuring
pattern, which needs every field to be visible. `self` may not be moved whole: it is not passed by value, returned,
stored or captured by value. The type's own `deinit` does not run again for that value, and the fields the body
has not moved out end after the body.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2414" reason="The interpreter still declares the destructor as drop(&var self); the by-value deinit receiver lands with the rename." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0284](../../../rfcs/3-integrated/rfc-0284-deinit-renaming-drop-and-a-by-value-destructor.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2414: The interpreter still declares the destructor as drop(&var self); the by-value deinit receiver lands with the rename._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.drop.legality-3}

`deinit` is not callable. A method call `x.deinit()`, the aspect-qualified call `Deinit::deinit(x)` and the use of
`Deinit::deinit` as a function value are errors. A method named `deinit` that is not the method of `Deinit` is an
ordinary method.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2414" reason="The aspect is still spelled Drop in the interpreter; the ban on calling deinit lands with the rename." -->

## `Copy` and `Deinit` are mutually exclusive

[A type may not implement both](#spec.ownership.copy-and-drop-are-mutually-exclusive.legality-1). A `Copy` value may be duplicated freely, so there is no single
point at which a destructor should run.

<details>
<summary>Formal rules</summary>

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0285](../../../rfcs/3-integrated/rfc-0285-deinit-without-an-object-safety-exception.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2414: The aspect is still spelled Drop in the interpreter; the ban on calling deinit lands with the rename._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.ownership.copy-and-drop-are-mutually-exclusive.legality-1}

No concrete type instantiation may implement both `Copy` and `Deinit`; overlapping conditional
implementations are rejected only when an instantiation would receive both aspects.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0071](../../../rfcs/3-integrated/rfc-0071-ownership-and-move-semantics.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle">
<summary>Tested by (4)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Ijk1X2NvcHlfYW5kX2Ryb3Bfbm9uX292ZXJsYXBwaW5nX2ltcGxzLm10bCIsInNvdXJjZSI6Ii8vIFJGQy0wMDcxIFx1MDBhNzQgZm9yYmlkcyBvbmUgKnR5cGUqIGhhdmluZyBib3RoIGBDb3B5YCBhbmQgYERyb3BgLiBJdCBkb2VzIG5vdFxuLy8gZm9yYmlkIGEgcHJvZ3JhbSBmcm9tIGNvbnRhaW5pbmcgYW4gaW1wbCBvZiBlYWNoLCBhbmQgdGhlIGNoZWNrIGFkZGVkIGZvclxuLy8gaXNzdWUgIzMwMiBpcyBkZWxpYmVyYXRlbHkgcHJlY2lzZSBhYm91dCB0aGUgZGlmZmVyZW5jZSBcdTIwMTQgYW4gYXBwcm94aW1hdGlvblxuLy8gdGhhdCByZWplY3RlZCBhbnkgYENvcHlgIGltcGwgYW5kIGBEcm9wYCBpbXBsIHNoYXJpbmcgYSB0YXJnZXQgY29uc3RydWN0b3Jcbi8vIHdvdWxkIHJlamVjdCBib3RoIGhhbHZlcyBvZiB0aGlzIGZpbGUuXG4vL1xuLy8gVHdvIHdheXMgdGhlIHR3byBpbXBscyBjYW4gY29leGlzdDpcblxuc3RydWN0IERpc2pvaW50PFQ+IGRlcml2ZXMgQ2xvbmUoLi4pLCBDb3B5KC4uKSB7XG4gICAgdmFsOiBULFxufVxuXG4vLyAxLiBQcm92YWJseSBkaXNqb2ludCBib3VuZHMuIE5vIGBUYCBpcyBib3RoIGBDb3B5YCBhbmQgYCFDb3B5YCwgc28gbm9cbi8vICAgIGluc3RhbnRpYXRpb24gb2YgYERpc2pvaW50PFQ+YCBldmVyIGhhcyBib3RoIGFzcGVjdHMuXG5cbmV4dGVuZDxUOiAhQ29weT4gRGlzam9pbnQ8VD46IERyb3Age1xuICAgIGZ1biBkcm9wKCZ2YXIgc2VsZikge31cbn1cblxuc3RydWN0IFJlYWNoPFQ+IGRlcml2ZXMgQ2xvbmUoLi4pLCBDb3B5KC4uKSB7XG4gICAgdmFsOiBULFxufVxuXG4vLyAyLiBBIGNvbmNyZXRlIHRhcmdldCBvdXRzaWRlIHRoZSBibGFua2V0J3MgcmVhY2guIGBTdHJpbmdgIGlzIG5vdCBgQ29weWAsXG4vLyAgICBzbyB0aGUgYmxhbmtldCBkb2VzIG5vdCBhcHBseSB0byBgUmVhY2g8U3RyaW5nPmAgYW5kIGl0IGlzIGZyZWUgdG9cbi8vICAgIGltcGxlbWVudCBgRHJvcGAuIFdpdGggYGk2NGAgaGVyZSBpbnN0ZWFkIHRoaXMgaXMgYSBcdTAwYTc0IHZpb2xhdGlvbiBcdTIwMTRcbi8vICAgIHNlZSBgdHlwZWNoZWNraW5nL3N0cnVjdHMvc3RhZ2U1X25lZ18zNV9jb3B5X2JsYW5rZXRfcmVhY2hlc19kcm9wX2luc3RhbnRpYXRpb24ubXRsYC5cblxuZXh0ZW5kIFJlYWNoPFN0cmluZz46IERyb3Age1xuICAgIGZ1biBkcm9wKCZ2YXIgc2VsZikge31cbn1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IGNvcHlhYmxlIDo9IERpc2pvaW50KHZhbCA9IDEpO1xuICAgIGFzc2VydChjb3B5YWJsZS52YWwgPT0gMSk7XG5cbiAgICBsZXQgZHJvcHBhYmxlIDo9IERpc2pvaW50KHZhbCA9IFwib3duZWRcIik7XG4gICAgYXNzZXJ0KCgmZHJvcHBhYmxlLnZhbCkubGVuKCkgPT0gNSk7XG5cbiAgICBsZXQgcmVhY2hlZCA6PSBSZWFjaCh2YWwgPSA3KTtcbiAgICBhc3NlcnQocmVhY2hlZC52YWwgPT0gNyk7XG5cbiAgICBsZXQgdW5yZWFjaGVkIDo9IFJlYWNoKHZhbCA9IFwib3V0c2lkZVwiKTtcbiAgICBhc3NlcnQoKCZ1bnJlYWNoZWQudmFsKS5sZW4oKSA9PSA3KTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL3N0cnVjdHMvOTVfY29weV9hbmRfZHJvcF9ub25fb3ZlcmxhcHBpbmdfaW1wbHMubXRsIiwibmFtZSI6Ijk1X2NvcHlfYW5kX2Ryb3Bfbm9uX292ZXJsYXBwaW5nX2ltcGxzLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDE1IiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCBib3RoIGJlIGdyYW50ZWQgdG8gb25lIHR5cGUiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJjb3B5X2NsYXNzX2tleXdvcmRfZXhjbHVkZXNfZHJvcF90MDAxNS5tdGwiLCJzb3VyY2UiOiIvLyBSRkMtMDIwNiBzZWN0aW9uIDI6IGBhc3BlY3QgQ29weTogIURyb3BgIGV4Y2x1ZGVzIHRoZSBwYWlyLCBzbyBhIGBjb3B5IHN0cnVjdGAgY2Fubm90IGFsc28gYmUgYERyb3BgLlxuY29weSBzdHJ1Y3QgSGFuZGxlIHsgZmQ6IGk2NCB9XG5leHRlbmQgSGFuZGxlOiBEcm9wIHsgZnVuIGRyb3AoJnZhciBzZWxmKSB7IH0gfSAvLyBFUlJPUltUMDAxNV1cblxuZnVuIG1haW4oKSB7fVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvYXNwZWN0cy9jb3B5X2NsYXNzX2tleXdvcmRfZXhjbHVkZXNfZHJvcF90MDAxNS5tdGwiLCJuYW1lIjoiY29weV9jbGFzc19rZXl3b3JkX2V4Y2x1ZGVzX2Ryb3BfdDAwMTUubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDE1IiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCBib3RoIGJlIGdyYW50ZWQgdG8gb25lIHR5cGUiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJzdGFnZTVfbmVnXzM0X2NvcHlfYW5kX2Ryb3Bfb3ZlcmxhcHBpbmdfY29uZGl0aW9uYWxfaW1wbHMubXRsIiwic291cmNlIjoiLy8gUkZDLTAwNzEgXHUwMGE3NCBhY3Jvc3MgdHdvICpjb25kaXRpb25hbCogaW1wbHMgKGlzc3VlICMzMDIpLlxuLy9cbi8vIE5laXRoZXIgaW1wbCB0YXJnZXQgaXMgY2xvc2VkLCBzbyB0aGUgZGVjbGFyYXRpb24tc2l0ZSBjaGVjayBpblxuLy8gYHR5cGVjaGVja2VyOjppbmZlcmVuY2VgIGNhbm5vdCBldmFsdWF0ZSBlaXRoZXIgb25lIFx1MjAxNCBpdCBpcyBgY29oZXJlbmNlYCdzXG4vLyBjcm9zcy1hc3BlY3Qgb3ZlcmxhcCBjaGVjayB0aGF0IHJlamVjdHMgdGhpcy4gVGhlIGJvdW5kcyBhcmUgbm90IGRpc2pvaW50OlxuLy8gYGk2NGAgaXMgYm90aCBgQ29weWAgYW5kIGBEaXNwbGF5YCwgc28gYE92ZXJsYXA8aTY0PmAgd291bGQgaGF2ZSBib3RoXG4vLyBhc3BlY3RzLCB3aGljaCBcdTAwYTc0IGZvcmJpZHMuXG5cbnN0cnVjdCBPdmVybGFwPFQ+IGRlcml2ZXMgQ2xvbmUoLi4pLCBDb3B5KC4uKSB7XG4gICAgdmFsOiBULFxufVxuXG5leHRlbmQ8VDogRGlzcGxheT4gT3ZlcmxhcDxUPjogRHJvcCB7XG4gICAgZnVuIGRyb3AoJnZhciBzZWxmKSB7fVxufVxuXG5mdW4gbWFpbigpIHt9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL3R5cGVjaGVja2luZy9zdHJ1Y3RzL3N0YWdlNV9uZWdfMzRfY29weV9hbmRfZHJvcF9vdmVybGFwcGluZ19jb25kaXRpb25hbF9pbXBscy5tdGwiLCJuYW1lIjoic3RhZ2U1X25lZ18zNF9jb3B5X2FuZF9kcm9wX292ZXJsYXBwaW5nX2NvbmRpdGlvbmFsX2ltcGxzLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDE1IiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCBib3RoIGJlIGdyYW50ZWQgdG8gb25lIHR5cGUiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJzdGFnZTVfbmVnXzM1X2NvcHlfYmxhbmtldF9yZWFjaGVzX2Ryb3BfaW5zdGFudGlhdGlvbi5tdGwiLCJzb3VyY2UiOiIvLyBSRkMtMDA3MSBcdTAwYTc0IHdoZXJlIGEgYENvcHlgIGJsYW5rZXQgYW5kIGEgY29uY3JldGUgYERyb3BgIGltcGwgbWVldCBhdCBvbmVcbi8vIGluc3RhbnRpYXRpb24gKGlzc3VlICMzMDIpLlxuLy9cbi8vIGBpNjRgIGlzIGBDb3B5YCwgc28gdGhlIGJsYW5rZXQgcmVhY2hlcyBgUmVhY2g8aTY0PmAgXHUyMDE0IHRoZSBleGFjdCB0eXBlIHRoZVxuLy8gYERyb3BgIGltcGwgdGFyZ2V0cy4gQ29udHJhc3QgdGhlIGFjY2VwdGVkIGNhc2UgaW5cbi8vIGBldmFsdWF0b3Ivc3RydWN0cy85NV9jb3B5X2FuZF9kcm9wX25vbl9vdmVybGFwcGluZ19pbXBscy5tdGxgLCB3aGljaCBpc1xuLy8gdGhpcyBwcm9ncmFtIHdpdGggYFN0cmluZ2AgaW4gcGxhY2Ugb2YgYGk2NGA6IHRoZSByZWplY3Rpb24gdHVybnMgb25cbi8vIHdoZXRoZXIgdGhlIGNvbmNyZXRlIGFyZ3VtZW50IHNhdGlzZmllcyB0aGUgYmxhbmtldCdzIGJvdW5kLCBub3Qgb24gdGhlXG4vLyB0d28gaW1wbHMgbWVyZWx5IHNoYXJpbmcgYSB0YXJnZXQgY29uc3RydWN0b3IuXG5cbnN0cnVjdCBSZWFjaDxUPiBkZXJpdmVzIENsb25lKC4uKSwgQ29weSguLikge1xuICAgIHZhbDogVCxcbn1cblxuZXh0ZW5kIFJlYWNoPGk2ND46IERyb3Age1xuICAgIGZ1biBkcm9wKCZ2YXIgc2VsZikge31cbn1cblxuZnVuIG1haW4oKSB7fVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvc3RydWN0cy9zdGFnZTVfbmVnXzM1X2NvcHlfYmxhbmtldF9yZWFjaGVzX2Ryb3BfaW5zdGFudGlhdGlvbi5tdGwiLCJuYW1lIjoic3RhZ2U1X25lZ18zNV9jb3B5X2JsYW5rZXRfcmVhY2hlc19kcm9wX2luc3RhbnRpYXRpb24ubXRsIn0="></details>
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

<!-- rfc.py:exemption kind="blocked" ref="metel-core#261" reason="Destructor invocation and drop order are not implemented yet -- non-empty Drop bodies are intentionally rejected until they are. Verified directly: the interpreter has no drop-at-scope-end mechanism to observe order against." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#261: Destructor invocation and drop order are not implemented yet -- non-empty Drop bodies are intentionally rejected until they are. Verified directly: the interpreter has no drop-at-scope-end mechanism to observe order against._</span>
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
