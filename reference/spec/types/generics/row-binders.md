---
sidebar_position: 14.6
---

# Row Binders

A generic parameter written `<..R>` binds a **row**, not a type. Its bare name stands for the
labelled fields wherever a row is expected
([legality-1](#spec.types.generics.row-binders.legality-1)):

```metel
fun read_tail<..R>(v: .{ .id: i32, R }) -> i32 { v.id }
extend<..R> .{ R }: Describe where R: Display { … }
fun forward<..R>(r: .{ R }) -> .{ R } { r }
```

| Written | Means |
|---|---|
| `.{ .id: i32, R }` | an anonymous record type with `id` and the fields of `R` |
| `.{ R }` | the anonymous record whose row is exactly `R` |
| `Packet<R>` | a nominal type applied to a row argument |
| `Handle.{ .fd, R }` | a residual of `Handle` whose remaining fields are `R` |
| `..{ .id: i32 }` | a row literal, usable where a row is expected |
| `where R: Display` | every field of `R` is `Display` |
| `where R: .{ .id: i32, .. }` | a structural bound on the row |
| `where R = ..{ .token: String, Rest }` | a row equation: `R` is `token` plus `Rest` |

A row is not a type: `v: R` is an error suggesting `.{ R }`, and `..R` is an error suggesting `R`
([legality-5](#spec.types.generics.row-binders.legality-5)). Values of `.{ R }` are anonymous
records: they may be moved, spread and mutated freely, which is what code that owns or writes
fields generically uses.

A borrowed row view accepts only an anonymous record. A borrowed struct goes to a bounded type
parameter, which reads it ([Row bounds](row-bounds.md#spec.types.generics.row-bounds.legality-11)),
and an owned struct is converted explicitly with `.{ ..s }`
([Open rows](open-rows.md#spec.types.generics.open-rows.legality-4))
([legality-6](#spec.types.generics.row-binders.legality-6)):

<!-- doc-example: skip reason="pending -- the errors are the point" -->
```metel
fun peek<..R>(v: &.{ .id: i32, R }) -> i32 { v.id }
peek(&.{ .id = 1, .name = "a" });   // OK
peek(&session);                     // error: a borrowed row view takes anonymous records only
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.generics.row-binders.legality-1}

A generic parameter written `<..R>` binds a field row. `R` is used bare in row positions: as a
record tail (`.{ .id: i32, R }`), as a whole anonymous record (`.{ R }`), as a row argument to a
nominal type (`Packet<R>`) and as a residual tail (`Handle.{ .fd, R }`). In a residual tail `R`
must exclude the labels the residual names. `R` is inferred from the arguments that mention it, by
ordinary unification; a row literal, `..{ .id: i32 }`, denotes exactly its listed fields, and an
open literal `..{ .id: i32, R }` requires `.id` to be provably absent from `R`. Row parameters are
erased.

<!-- rfc.py:last_reviewed 73ce0fe77e2f6045a967470f0b07b9523892bbdf -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0208](../../../../rfcs/3-integrated/rfc-0208-row-only-generic-parameters.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (3)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJvd19iaW5kZXJfYXNfYV9ub21pbmFsX3Jvd19hcmd1bWVudF93aXRoX2FfZmllbGRfd2lzZV9ib3VuZC5tdGwiLCJzb3VyY2UiOiIvLyBSRkMtMDIwODogYSBiaW5kZXIgd3JpdHRlbiBhcyBhIGdlbmVyaWMgYXJndW1lbnQgKGBQYWNrZXQ8Uj5gKSBpcyB0aGUgcm93IGFyZ3VtZW50LCBhbmQgYHdoZXJlIFI6IENvcHlgIGlzIGZpZWxkLXdpc2UuXG5hc3BlY3QgTWFyayB7IGZ1biBtYXJrKCZzZWxmKSAtPiBpNjQ7IH1cbnJlY29yZCBQYWNrZXQ8cmVjb3JkIFI+IHsgZGF0YTogLnsgLi5SIH0gfVxuZnVuIGR1cGxpY2F0ZTwuLlI+KHA6IFBhY2tldDxSPikgLT4gKC57IFIgfSwgLnsgUiB9KSB3aGVyZSBSOiBDb3B5IHtcbiAgICBsZXQgZCA6PSBwLmRhdGE7XG4gICAgKGQsIGQpXG59XG5leHRlbmQ8Li5SPiBQYWNrZXQ8Uj46IE1hcmsgd2hlcmUgUjogQ29weSB7IGZ1biBtYXJrKCZzZWxmKSAtPiBpNjQgeyAxIH0gfVxuZnVuIG1haW4oKSB7XG4gICAgbGV0IHAgOj0gUGFja2V0KGRhdGEgPSAueyAuYSA9IDEgfSk7XG4gICAgYXNzZXJ0KHAubWFyaygpID09IDEpO1xuICAgIGxldCBwYWlyIDo9IGR1cGxpY2F0ZShwKTtcbiAgICBhc3NlcnQocGFpci4wLmEgKyBwYWlyLjEuYSA9PSAyKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2dlbmVyaWNzL3Jvd19iaW5kZXJfYXNfYV9ub21pbmFsX3Jvd19hcmd1bWVudF93aXRoX2FfZmllbGRfd2lzZV9ib3VuZC5tdGwiLCJuYW1lIjoicm93X2JpbmRlcl9hc19hX25vbWluYWxfcm93X2FyZ3VtZW50X3dpdGhfYV9maWVsZF93aXNlX2JvdW5kLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJvd19iaW5kZXJfYmFyZV90YWlsX3Rha2VzX2FuZF9ib3Jyb3dzX2FuX29wZW5fcmVjb3JkLm10bCIsInNvdXJjZSI6Ii8vIFJGQy0wMjA4OiBgPC4uUj5gIGJpbmRzIGEgcm93OyBpdHMgYmFyZSBuYW1lIGlzIHRoZSB0YWlsIG9mIGFuIG9wZW4gcmVjb3JkIHR5cGUsIGJ5IHZhbHVlIGFuZCB0aHJvdWdoIGEgcmVmZXJlbmNlLlxuZnVuIGdldF94PC4uUj4ocDogLnsgLng6IGk2NCwgUiB9KSAtPiBpNjQgeyBwLnggfVxuZnVuIGdldF94X3JlZjwuLlI+KHA6ICYueyAueDogaTY0LCBSIH0pIC0+IGk2NCB7IHAueCB9XG5mdW4gbWFpbigpIHtcbiAgICBhc3NlcnQoZ2V0X3goLnsgLnggPSAxLCAubmFtZSA9IFwiYVwiLnRvX3N0cmluZygpIH0pID09IDEpO1xuICAgIGxldCB3aWRlIDo9IC57IC54ID0gMiwgLm5hbWUgPSBcImFkYVwiIH07XG4gICAgYXNzZXJ0KGdldF94X3JlZigmd2lkZSkgPT0gMik7XG4gICAgYXNzZXJ0KHdpZGUubmFtZSA9PSBcImFkYVwiKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2dlbmVyaWNzL3Jvd19iaW5kZXJfYmFyZV90YWlsX3Rha2VzX2FuZF9ib3Jyb3dzX2FuX29wZW5fcmVjb3JkLm10bCIsIm5hbWUiOiJyb3dfYmluZGVyX2JhcmVfdGFpbF90YWtlc19hbmRfYm9ycm93c19hbl9vcGVuX3JlY29yZC5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJvd19iaW5kZXJfbGl0ZXJhbF9yb3dzX2FzX25vbWluYWxfYXJndW1lbnRzLm10bCIsInNvdXJjZSI6Ii8vIFJGQy0wMjA4OiBsaXRlcmFsIHJvd3Mgd2l0aCBhIGJhcmUgYmluZGVyIHRhaWwgYXMgbm9taW5hbCBhcmd1bWVudHMgKGBSZXE8Li57IC5ob3N0OiBTdHJpbmcsIFIgfT5gKS5cbnJlY29yZCBSZXE8cmVjb3JkIFI+IHsgZGF0YTogLnsgLi5SIH0gfVxuZnVuIGVtcHR5KCkgLT4gUmVxPC4ue30+IHsgUmVxKGRhdGEgPSAue30pIH1cbmZ1biBhZGRfaG9zdDwuLlI6ICF7IC5ob3N0IH0+KHI6IFJlcTxSPiwgaDogU3RyaW5nKSAtPiBSZXE8Li57IC5ob3N0OiBTdHJpbmcsIFIgfT4ge1xuICAgIFJlcShkYXRhID0gLnsgLmhvc3QgPSBoLCAuLnIuZGF0YSB9KVxufVxuZXh0ZW5kPC4uUjogLnsgLmhvc3Q6IFN0cmluZywgLi4gfT4gUmVxPFI+IHtcbiAgICBmdW4gYnVpbGQoc2VsZikgLT4gU3RyaW5nIHsgXCJHRVQgXCIgKyBzZWxmLmRhdGEuaG9zdCB9XG59XG5mdW4gbWFpbigpIHtcbiAgICBhc3NlcnQoYWRkX2hvc3QoZW1wdHkoKSwgXCJhLmNvbVwiKS5idWlsZCgpID09IFwiR0VUIGEuY29tXCIpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvZ2VuZXJpY3Mvcm93X2JpbmRlcl9saXRlcmFsX3Jvd3NfYXNfbm9taW5hbF9hcmd1bWVudHMubXRsIiwibmFtZSI6InJvd19iaW5kZXJfbGl0ZXJhbF9yb3dzX2FzX25vbWluYWxfYXJndW1lbnRzLm10bCJ9"></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.generics.row-binders.legality-2}

A row binder takes every form of row bound ([Row bounds](row-bounds.md#spec.types.generics.row-bounds.legality-8)),
at the binder or in a `where` clause with the same meaning: `<..R: .{ .id: i32, .. }>`, absence
bounds `<..R: !{ .token }>`, and negative entries. A bound's right-hand side is a shape, written
`.{ … }`. A field-wise bound, `where R: A`, requires every field of `R` to implement `A`.

<!-- rfc.py:last_reviewed 73ce0fe77e2f6045a967470f0b07b9523892bbdf -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (3)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJvd19iaW5kZXJfYXNfYV9ub21pbmFsX3Jvd19hcmd1bWVudF93aXRoX2FfZmllbGRfd2lzZV9ib3VuZC5tdGwiLCJzb3VyY2UiOiIvLyBSRkMtMDIwODogYSBiaW5kZXIgd3JpdHRlbiBhcyBhIGdlbmVyaWMgYXJndW1lbnQgKGBQYWNrZXQ8Uj5gKSBpcyB0aGUgcm93IGFyZ3VtZW50LCBhbmQgYHdoZXJlIFI6IENvcHlgIGlzIGZpZWxkLXdpc2UuXG5hc3BlY3QgTWFyayB7IGZ1biBtYXJrKCZzZWxmKSAtPiBpNjQ7IH1cbnJlY29yZCBQYWNrZXQ8cmVjb3JkIFI+IHsgZGF0YTogLnsgLi5SIH0gfVxuZnVuIGR1cGxpY2F0ZTwuLlI+KHA6IFBhY2tldDxSPikgLT4gKC57IFIgfSwgLnsgUiB9KSB3aGVyZSBSOiBDb3B5IHtcbiAgICBsZXQgZCA6PSBwLmRhdGE7XG4gICAgKGQsIGQpXG59XG5leHRlbmQ8Li5SPiBQYWNrZXQ8Uj46IE1hcmsgd2hlcmUgUjogQ29weSB7IGZ1biBtYXJrKCZzZWxmKSAtPiBpNjQgeyAxIH0gfVxuZnVuIG1haW4oKSB7XG4gICAgbGV0IHAgOj0gUGFja2V0KGRhdGEgPSAueyAuYSA9IDEgfSk7XG4gICAgYXNzZXJ0KHAubWFyaygpID09IDEpO1xuICAgIGxldCBwYWlyIDo9IGR1cGxpY2F0ZShwKTtcbiAgICBhc3NlcnQocGFpci4wLmEgKyBwYWlyLjEuYSA9PSAyKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2dlbmVyaWNzL3Jvd19iaW5kZXJfYXNfYV9ub21pbmFsX3Jvd19hcmd1bWVudF93aXRoX2FfZmllbGRfd2lzZV9ib3VuZC5tdGwiLCJuYW1lIjoicm93X2JpbmRlcl9hc19hX25vbWluYWxfcm93X2FyZ3VtZW50X3dpdGhfYV9maWVsZF93aXNlX2JvdW5kLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJvd19iaW5kZXJfbGl0ZXJhbF9yb3dzX2FzX25vbWluYWxfYXJndW1lbnRzLm10bCIsInNvdXJjZSI6Ii8vIFJGQy0wMjA4OiBsaXRlcmFsIHJvd3Mgd2l0aCBhIGJhcmUgYmluZGVyIHRhaWwgYXMgbm9taW5hbCBhcmd1bWVudHMgKGBSZXE8Li57IC5ob3N0OiBTdHJpbmcsIFIgfT5gKS5cbnJlY29yZCBSZXE8cmVjb3JkIFI+IHsgZGF0YTogLnsgLi5SIH0gfVxuZnVuIGVtcHR5KCkgLT4gUmVxPC4ue30+IHsgUmVxKGRhdGEgPSAue30pIH1cbmZ1biBhZGRfaG9zdDwuLlI6ICF7IC5ob3N0IH0+KHI6IFJlcTxSPiwgaDogU3RyaW5nKSAtPiBSZXE8Li57IC5ob3N0OiBTdHJpbmcsIFIgfT4ge1xuICAgIFJlcShkYXRhID0gLnsgLmhvc3QgPSBoLCAuLnIuZGF0YSB9KVxufVxuZXh0ZW5kPC4uUjogLnsgLmhvc3Q6IFN0cmluZywgLi4gfT4gUmVxPFI+IHtcbiAgICBmdW4gYnVpbGQoc2VsZikgLT4gU3RyaW5nIHsgXCJHRVQgXCIgKyBzZWxmLmRhdGEuaG9zdCB9XG59XG5mdW4gbWFpbigpIHtcbiAgICBhc3NlcnQoYWRkX2hvc3QoZW1wdHkoKSwgXCJhLmNvbVwiKS5idWlsZCgpID09IFwiR0VUIGEuY29tXCIpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvZ2VuZXJpY3Mvcm93X2JpbmRlcl9saXRlcmFsX3Jvd3NfYXNfbm9taW5hbF9hcmd1bWVudHMubXRsIiwibmFtZSI6InJvd19iaW5kZXJfbGl0ZXJhbF9yb3dzX2FzX25vbWluYWxfYXJndW1lbnRzLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJvd19iaW5kZXJfc2hhcGVfYm91bmRzX3NlbGVjdF9yb3dfY29uZGl0aW9uYWxfaW1wbHMubXRsIiwic291cmNlIjoiLy8gUkZDLTAyMDg6IHJvdy1zaGFwZSBib3VuZHMgb24gYSBiaW5kZXIgKGA8Li5SOiAueyAubmFtZTogU3RyaW5nLCAuLiB9PmAsIGA8Li5SOiAheyAubmFtZSB9PmApIHNlbGVjdCBkaXNqb2ludCByb3cgaW1wbHMuXG5hc3BlY3QgRGVzY3JpYmUgeyBmdW4gZGVzY3JpYmUoJnNlbGYpIC0+IFN0cmluZzsgfVxuZXh0ZW5kPC4uUjogLnsgLm5hbWU6IFN0cmluZywgLi4gfT4gLnsgUiB9OiBEZXNjcmliZSB7XG4gICAgZnVuIGRlc2NyaWJlKCZzZWxmKSAtPiBTdHJpbmcgeyBcIm5hbWVkICR7c2VsZi5uYW1lfVwiIH1cbn1cbmV4dGVuZDwuLlI6ICF7IC5uYW1lIH0+IC57IFIgfTogRGVzY3JpYmUge1xuICAgIGZ1biBkZXNjcmliZSgmc2VsZikgLT4gU3RyaW5nIHsgXCJhbm9ueW1vdXNcIiB9XG59XG5mdW4gbWFpbigpIHtcbiAgICBhc3NlcnQoLnsgLm5hbWUgPSBcImFkYVwiLCAuYWdlID0gMzYgfS5kZXNjcmliZSgpID09IFwibmFtZWQgYWRhXCIpO1xuICAgIGFzc2VydCgueyAuYWdlID0gMzYgfS5kZXNjcmliZSgpID09IFwiYW5vbnltb3VzXCIpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvZ2VuZXJpY3Mvcm93X2JpbmRlcl9zaGFwZV9ib3VuZHNfc2VsZWN0X3Jvd19jb25kaXRpb25hbF9pbXBscy5tdGwiLCJuYW1lIjoicm93X2JpbmRlcl9zaGFwZV9ib3VuZHNfc2VsZWN0X3Jvd19jb25kaXRpb25hbF9pbXBscy5tdGwifQ=="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.generics.row-binders.legality-3}

A row equation, `where R = ..{ .label: Type, Rest }`, decomposes `R` into the named field and a
remainder `Rest` that lacks it; several equations may apply to one row, and a method may state an
equation on its impl's row. An equation whose row ends in an anonymous tail is the equivalent bound,
`where R: .{ .label: Type, .. }`.

<!-- rfc.py:last_reviewed 73ce0fe77e2f6045a967470f0b07b9523892bbdf -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InJvd19iaW5kZXJfZXF1YXRpb25fd2l0aF9hX3Jvd19saXRlcmFsLm10bCIsInNvdXJjZSI6Ii8vIFJGQy0wMjA4OiBhIHJvdyBlcXVhdGlvbiBvdmVyIHJvdyBiaW5kZXJzLCBgd2hlcmUgUiA9IC4ueyAuZXh0cmE6IGk2NCwgUmVzdCB9YC5cbmZ1biBzcGxpdDwuLlIsIC4uUmVzdD4ocDogLnsgLnRva2VuOiBpNjQsIFIgfSkgLT4gaTY0XG53aGVyZSBSID0gLi57IC5leHRyYTogaTY0LCBSZXN0IH1cbntcbiAgICBwLnRva2VuICsgcC5leHRyYVxufVxuZnVuIG1haW4oKSB7XG4gICAgYXNzZXJ0KHNwbGl0KC57IC50b2tlbiA9IDEsIC5leHRyYSA9IDIsIC5vdGhlciA9IDMgfSkgPT0gMyk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9nZW5lcmljcy9yb3dfYmluZGVyX2VxdWF0aW9uX3dpdGhfYV9yb3dfbGl0ZXJhbC5tdGwiLCJuYW1lIjoicm93X2JpbmRlcl9lcXVhdGlvbl93aXRoX2Ffcm93X2xpdGVyYWwubXRsIn0="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.generics.row-binders.legality-4}

A row-bound parameter takes no explicit type argument; a call infers it.

##### Legality Rule {#spec.types.generics.row-binders.legality-5}

A row where a type is expected (`v: R`, `List<R>`, `-> R`) is an error suggesting `.{ R }`; a type
where a row is expected (`.{ T }`, `Packet<T>` for a row parameter) is an error suggesting `..T`;
extraction applied to a row (`..R`) is an error suggesting `R`.

<!-- rfc.py:last_reviewed 73ce0fe77e2f6045a967470f0b07b9523892bbdf -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (3)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlAwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6ImlzIG5vdCBhIHJvdyBiaW5kZXIiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJwYXJzZV9lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6Im5lZ19iYXJlX3RhaWxfbmFtaW5nX2FfcmVjb3JkX3BhcmFtZXRlcl9pc19wMDAwMS5tdGwiLCJzb3VyY2UiOiIvLyBSRkMtMDIwODogYSBiYXJlIHRhaWwgbmFtaW5nIGEgcGFyYW1ldGVyIHRoYXQgaXMgbm90IGEgcm93IGJpbmRlci5cbmZ1biBmPHJlY29yZCBSPih2OiAueyAueDogaTY0LCBSIH0pIC0+IGk2NCB7IHYueCB9XG5mdW4gbWFpbigpIHt9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL3R5cGVjaGVja2luZy9nZW5lcmljcy9uZWdfYmFyZV90YWlsX25hbWluZ19hX3JlY29yZF9wYXJhbWV0ZXJfaXNfcDAwMDEubXRsIiwibmFtZSI6Im5lZ19iYXJlX3RhaWxfbmFtaW5nX2FfcmVjb3JkX3BhcmFtZXRlcl9pc19wMDAwMS5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlAwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6ImlzIGFscmVhZHkgYSByb3ciLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJwYXJzZV9lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6Im5lZ19leHRyYWN0aW9uX2FwcGxpZWRfdG9fYV9yb3dfYmluZGVyX2lzX3AwMDAxLm10bCIsInNvdXJjZSI6Ii8vIFJGQy0wMjA4OiBgLi5SYCBvbiBhIHJvdyBiaW5kZXI7IHRoZSBlcnJvciBzdWdnZXN0cyBgUmAuXG5mdW4gZjwuLlI+KHY6IC57IC4uUiB9KSAtPiBpNjQgeyAwIH1cbmZ1biBtYWluKCkge31cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL2dlbmVyaWNzL25lZ19leHRyYWN0aW9uX2FwcGxpZWRfdG9fYV9yb3dfYmluZGVyX2lzX3AwMDAxLm10bCIsIm5hbWUiOiJuZWdfZXh0cmFjdGlvbl9hcHBsaWVkX3RvX2Ffcm93X2JpbmRlcl9pc19wMDAwMS5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlAwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6ImlzIGEgcm93LCBub3QgYSB0eXBlIiwibGluZSI6bnVsbCwic3RhdHVzIjoicGFyc2VfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJuZWdfcm93X2JpbmRlcl93cml0dGVuX2FzX2FfdHlwZV9pc19wMDAwMS5tdGwiLCJzb3VyY2UiOiIvLyBSRkMtMDIwODogYSByb3cgYmluZGVyIHdoZXJlIGEgdHlwZSBpcyBleHBlY3RlZDsgdGhlIGVycm9yIHN1Z2dlc3RzIGAueyBSIH1gLlxuZnVuIGY8Li5SPih2OiBSKSAtPiBpNjQgeyAwIH1cbmZ1biBtYWluKCkge31cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL2dlbmVyaWNzL25lZ19yb3dfYmluZGVyX3dyaXR0ZW5fYXNfYV90eXBlX2lzX3AwMDAxLm10bCIsIm5hbWUiOiJuZWdfcm93X2JpbmRlcl93cml0dGVuX2FzX2FfdHlwZV9pc19wMDAwMS5tdGwifQ=="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.types.generics.row-binders.legality-6}

A borrowed row view, `&.{ … R }` or `&var .{ … R }`, accepts only a reference to an anonymous
record or tuple. A reference to a struct or residual is rejected, so dereferencing, whole-value
assignment and the implementations of `.{ R }` never act on a nominal value's storage.

> **Pending** metel-core#2138 the implementation accepts a borrowed named record in a borrowed open-row view.

<!-- rfc.py:last_reviewed 43e8c1e259fe12c450f3e04e3bb28c0825c569d6 -->

</details>
