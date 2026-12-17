---
sidebar_position: 10
---

# Native Declarations (Standard Library Only)

> **Pending** metel-core#2553 the current interpreter uses the earlier form `native(@std.core.key)`, keyed by a dotted name.

## Native Declarations

The standard library declares the operations the host provides with the attribute `@native`: [a
function, a method in an `extend` block, or a type declared without a
body](#spec.functions.native-declarations.legality-1). From the caller's side a native function is an ordinary function, imported,
checked and called like any other.

<!-- doc-example: skip reason="pending: @native is not yet implemented" -->
```metel
@native pub fun println<T: Display>(x: T);
extend String { @native pub fun len(&self) -> i64; }
extend u32: From<i64> { @native fun from(value: i64) -> u32; }
```

[`@native` is std-only](#spec.functions.native-declarations.legality-2): used outside the standard library it is `T0045`. [It applies
only where the host can name the item](#spec.functions.native-declarations.legality-3): a module-level declaration, or a member of a
module-level `extend` block whose target names no block-local type. An aspect's member is a
requirement on every implementation, so `@native` there is rejected by its receiver kind; the
implementations' methods are native instead. [Every parameter of a native function has a written
type](#spec.functions.native-declarations.legality-4), and an omitted return type is `()`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.functions.native-declarations.legality-1}

A declaration carrying `@native` is a function, a method in an `extend` block, or an opaque `type` declaration, and has no body: it ends with `;`. A `@native` declaration with a body, and `@native` on a type alias (`@native pub type Word := i64;`) or on an associated type's definition, is rejected with `T0059`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="@native is not yet implemented; the current interpreter parses native(@key)." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0249](../../../rfcs/3-integrated/rfc-0249-lang-items-replace-aspect-declaration-properties.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: @native is not yet implemented; the current interpreter parses native(@key)._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.functions.native-declarations.legality-2}

`@native` is a std-only attribute: an application outside the standard library is rejected with `T0045`.

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Not run yet</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDQ1IiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibmF0aXZlX291dHNpZGVfc3RkLm10bCIsInNvdXJjZSI6Ii8vIGBAbmF0aXZlYCBpcyBhIHN0ZC1vbmx5IGF0dHJpYnV0ZTsgYSB1c2VyIG1vZHVsZSB0aGF0IHdyaXRlcyBpdCBpcyByZWplY3RlZC5cbkBuYXRpdmUgZnVuIHNob3V0KHg6IFN0cmluZyk7IC8vIEVSUk9SW1QwMDQ1XVxuXG5mdW4gbWFpbigpIHt9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL3R5cGVjaGVja2luZy9uYXRpdmVfb3V0c2lkZV9zdGQubXRsIiwibmFtZSI6Im5hdGl2ZV9vdXRzaWRlX3N0ZC5tdGwifQ=="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.functions.native-declarations.legality-3}

`@native` applies to a module-level declaration or to a member of a module-level `extend` block whose target mentions no block-local type; elsewhere, and on a member declared in an aspect, it is rejected with `T0059`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="@native is not yet implemented; the current interpreter parses native(@key)." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: @native is not yet implemented; the current interpreter parses native(@key)._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.functions.native-declarations.legality-4}

Every parameter of a native function has a written type. An omitted return type denotes `()`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="@native is not yet implemented; the current interpreter parses native(@key)." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: @native is not yet implemented; the current interpreter parses native(@key)._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Native Bindings

A native declaration has no key: [its binding is its identity](#spec.functions.native-bindings.legality-1), made of its
resolved target pattern, its aspect instance (for a method of an aspect impl) and its member name.
`extend u32: From<i64>` and `extend u32: From<Char>` give two bindings for `from`. A generic impl's own
type parameters are numbered `_0`, `_1`, .. by first occurrence in the target pattern and then the
aspect instance, so renaming or reordering them changes nothing; a record's labels are sorted first.
Bindings are displayed as paths, `std::core::u32::From<i64>::from`, but are compared by their parts.

[Two native declarations with the same binding are an error](#spec.functions.native-bindings.legality-2) when the standard
library is loaded, including two impls with disjoint conditions; such a method is routed through a
native free function, whose binding is unique. [The host's table gives each binding's elaborated
signature](#spec.functions.native-bindings.legality-3), and the declaration must agree with it in every part: its stage, its
static parameters with their sorts, one evidence slot per bound, its value parameters with their
passing modes, and its result. [The signature is compared in a canonical form](#spec.functions.native-bindings.legality-5).

An associated type the impl fixes is substituted, a projection a bound fixes by equality (`S::Item` with
`S: Source<Item = i64>`) is replaced by its value, and a remaining projection is encoded by the aspect
instance that declares the associated type, applied to the parameter, and the associated type's
identity, whatever route through super-aspects reaches it.

Evidence slots follow the bounds in
declaration order, and the host receives a projection's evidence through the first route in
declaration order, depth first. A method's own generic parameters are numbered after the impl's, and
an impl parameter that occurs in neither the target nor the aspect instance after those that do. The
numbering identifies the binding only: the host routine receives its static parameters and evidence in
the declaration's order, and the compiler maps each slot to its number, so for
`extend<B: Display, A: Copy> Pair<A, B>` the host's static slots are `B`, `A` (`_1`, `_0`). A host entry
that no declaration binds is a warning for the host.

[A host routine may be marked for compile time](#spec.functions.native-bindings.dynamics-2), which
declares it deterministic and free of effects; only such routines run during compile-time evaluation.
`print`, `println` and `clock` are not. A relation a signature cannot express yet, such as the storage
`List<T>::as_slice` borrows, is the binding's documented contract: the host must honour it, the check
does not verify it, and callers are not checked against it.

[A by-value parameter moves into the host](#spec.functions.native-bindings.dynamics-1), which owns the value from then on. There
is no native `deinit`: a `Deinit` implementation is written in Metel and calls native helpers through
borrows, so [`@native` on the method that implements `Deinit`](#spec.functions.native-bindings.legality-4) is rejected. Native
code is trusted: these checks compare declarations with the host's table and do not prove the host
correct.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.functions.native-bindings.legality-1}

The binding of a native declaration is the triple of its resolved target pattern, with an impl's own type parameters numbered by first occurrence in the target and then the aspect instance and record labels sorted, its aspect instance if it is a method of an aspect impl, and its member name. A free function's or type's binding is its resolved path.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="@native bindings are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: @native bindings are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.functions.native-bindings.legality-2}

Two native declarations with the same binding are an error when the standard library is loaded.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="@native bindings are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: @native bindings are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.functions.native-bindings.legality-3}

A native declaration whose binding has no host entry, or whose elaborated signature differs from the entry's in stage, static parameters, evidence slots, value parameters and their passing modes, or result, is an error when the standard library is loaded, naming the binding and the part.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="@native bindings are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: @native bindings are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.functions.native-bindings.legality-4}

`@native` on the method of an implementation of the aspect keyed `deinit` is rejected with `T0059`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="@native bindings are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: @native bindings are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.functions.native-bindings.dynamics-1}

An argument passed by value to a native function moves into the host routine; the caller does not drop it. Arguments passed by `&` and `&var` are borrows.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="@native bindings are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: @native bindings are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.functions.native-bindings.legality-5}

Before comparison, a native signature substitutes the associated types its impl fixes and the
projections its bounds fix by equality; each remaining projection is encoded by the declaring aspect
instance applied to its parameter and the associated type's identity, independent of the super-aspect
route. Evidence slots are ordered by the bounds' declaration order; a method's own generic parameters
are numbered after the impl's, and impl parameters absent from the binding's parts after those present.
The numbering identifies the binding; the host signature's static parameters and evidence slots are in
the declaration's order, each mapped to its number, and the comparison is made through that mapping.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="@native bindings are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: @native bindings are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.functions.native-bindings.dynamics-2}

Only a host routine marked for compile time runs during compile-time evaluation; such a routine is
deterministic and has no effect outside the compiler. A relation of a native signature that the
signature cannot express is the binding's documented contract and is not checked.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="@native bindings are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: @native bindings are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Opaque Host Types

[A `type` declaration with no definition and `@native` declares an opaque
type](#spec.functions.opaque-host-types.legality-1): its values exist, its representation belongs to the host, and Metel code
reaches them only through the standard library's functions and impls. The primitive types are opaque
types ([Primitive Types](../types/primitives.md)).

<!-- doc-example: skip reason="pending: opaque host types are not yet implemented" -->
```metel
@lang::u8 @native
pub copy type u8;

@lang::string @native
pub type String;
extend String: Clone { @native fun clone(&self) -> String; }
```

Each opaque type has a host *descriptor*: its representation kind (`bool`, `char`, a signed or
unsigned integer of some width, a float of some width, or `opaque`), its size and alignment, whether
its representation can be copied bit for bit, and whether the host releases something when a value
ends, a *host destructor*. [A `Copy` opaque type is bit-copyable and has no host destructor, and a type
with a host destructor is not `Copy`](#spec.functions.opaque-host-types.legality-2). [The host destructor ends a run-time
representation](#spec.functions.opaque-host-types.dynamics-1) as the last step of the ordinary end of a value; it is not a `Deinit`
impl, so `String: !Deinit` holds.

[An opaque type takes declaration clauses like any named type](#spec.functions.opaque-host-types.legality-3): `pub copy type u8;`
grants `Copy`, and its `Clone` copies the representation. An opaque type has no fields, so no other
derivation applies; `derives Clone` without `Copy`, or `derives Eq`, is `T0046`, and such an aspect is
written in an `extend` with native methods.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.functions.opaque-host-types.legality-1}

A `type` declaration with no definition that carries `@native` declares an opaque type whose representation is the host's, described by a host descriptor of a representation kind, a size, an alignment, a bit-copyable flag and a host-destructor flag.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="Opaque host types are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0249](../../../rfcs/3-integrated/rfc-0249-lang-items-replace-aspect-declaration-properties.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: Opaque host types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.functions.opaque-host-types.legality-2}

An opaque type that implements `Copy` has a bit-copyable descriptor and no host destructor; an opaque type with a host destructor does not implement `Copy`. A violation is an error when the standard library is loaded.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="Opaque host types are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: Opaque host types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.functions.opaque-host-types.legality-3}

An opaque type accepts a class keyword, a colon list and a `derives` clause. Its only derivable aspect is `Copy`, with the `Clone` that `Copy` provides; any other `derives` entry is rejected with `T0046`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="Opaque host types are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: Opaque host types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.functions.opaque-host-types.dynamics-1}

When a run-time value of an opaque type with a host destructor ends, the host destructor runs once, as the last step of ending the value. It is not an implementation of `Deinit`. A value the compiler holds during compile-time evaluation is the compiler's data: ending it runs no host code.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2553" reason="Opaque host types are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2553: Opaque host types are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

