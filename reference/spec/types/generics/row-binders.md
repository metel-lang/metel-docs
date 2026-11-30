---
sidebar_position: 14.6
---

# Row Binders

A generic parameter written `<..R>` binds a **row**, not a type. Its bare name stands for the
labelled fields wherever a row is expected
([legality-1](#spec.types.generics.row-binders.legality-1)):

<!-- doc-example: skip reason="pending -- the row binder" -->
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

> **Pending** metel-core#2167 the row binder.

<!-- rfc.py:last_reviewed 16eb6d0c86c0fa7402ed0b6aeef5dd92fa2a1584 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0208](../../../../rfcs/3-integrated/rfc-0208-row-only-generic-parameters.md)_</span>
<!-- rfc.py:origins:end -->

##### Legality Rule {#spec.types.generics.row-binders.legality-2}

A row binder takes every form of row bound ([Row bounds](row-bounds.md#spec.types.generics.row-bounds.legality-8)),
at the binder or in a `where` clause with the same meaning: `<..R: .{ .id: i32, .. }>`, absence
bounds `<..R: !{ .token }>`, and negative entries. A bound's right-hand side is a shape, written
`.{ … }`. A field-wise bound, `where R: A`, requires every field of `R` to implement `A`.

> **Pending** metel-core#2167 bounds on a row binder.

<!-- rfc.py:last_reviewed 16eb6d0c86c0fa7402ed0b6aeef5dd92fa2a1584 -->

##### Legality Rule {#spec.types.generics.row-binders.legality-3}

A row equation, `where R = ..{ .label: Type, Rest }`, decomposes `R` into the named field and a
remainder `Rest` that lacks it; several equations may apply to one row, and a method may state an
equation on its impl's row. An equation whose row ends in an anonymous tail is the equivalent bound,
`where R: .{ .label: Type, .. }`.

> **Pending** metel-core#2167 the respelled row equation.

<!-- rfc.py:last_reviewed 16eb6d0c86c0fa7402ed0b6aeef5dd92fa2a1584 -->

##### Legality Rule {#spec.types.generics.row-binders.legality-4}

A row-bound parameter takes no explicit type argument; a call infers it.

##### Legality Rule {#spec.types.generics.row-binders.legality-5}

A row where a type is expected (`v: R`, `List<R>`, `-> R`) is an error suggesting `.{ R }`; a type
where a row is expected (`.{ T }`, `Packet<T>` for a row parameter) is an error suggesting `..T`;
extraction applied to a row (`..R`) is an error suggesting `R`.

> **Pending** metel-core#2167 the row-binder kind errors.

<!-- rfc.py:last_reviewed 16eb6d0c86c0fa7402ed0b6aeef5dd92fa2a1584 -->

##### Legality Rule {#spec.types.generics.row-binders.legality-6}

A borrowed row view, `&.{ … R }` or `&var .{ … R }`, accepts only a reference to an anonymous
record or tuple. A reference to a struct or residual is rejected, so dereferencing, whole-value
assignment and the implementations of `.{ R }` never act on a nominal value's storage.

> **Pending** metel-core#2167 the implementation accepts a borrowed named record in a borrowed open-row view.

</details>
