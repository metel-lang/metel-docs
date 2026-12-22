---
sidebar_position: 1
---

# Compiler Attributes

> **Pending** metel-core#2566 attributes are not yet implemented in the current interpreter.

## The Attribute Table

The compiler's attributes are declared in `std::lang`, the compiler's table, and identified there by
name; `std::attr` re-exports those user code writes, and the prelude exports `std::attr`'s names.
[Each one has a row below, and its row is its whole meaning](#spec.attributes.the-attribute-table.legality-1).

| Attribute | Kind | Meaning |
|---|---|---|
| `@inline`, `@no_inline`, `@cold` | `Fun` | A hint; never changes behaviour |
| `@must_use`, `@must_use(note = Some(..))` | `Fun`, `AspectFun`, `Struct`, `Enum` | Warns when a result is discarded |
| `@deprecated(note)`, `@deprecated(note, since = Some(..))` | `Named` | Warns at each use outside the declaring module |
| `@doc(text)` | `Any` | Documentation; `///` comments are read as it |
| `@repeatable` | `ComptimeFun` | The attribute may be applied more than once to one item |
| `@std_only` | `ComptimeFun` | The attribute may be used only in the standard library |
| `@lang::copy`, `@lang::some`, .. | per key | The compiler knows the item by that role (standard library only) |
| `@native` | `Fun`, `Type` | The host provides the item (standard library only) |
| `@drops_only(T)` | `Fun` | The function only drops values of the type parameter `T`; on a `deinit`, dropping uses fewer anchors ([borrow checking](../ownership/borrow-checking.md#spec.ownership.borrow-checking.liveness.legality-4)) |
| `@inherited`, `@allow`, `@warn`, `@deny`, `@repr`, `@extern`, `@test` | `Any` | Reserved |

[`std::lang` declares exactly these attributes, with these declarations](#spec.attributes.the-attribute-table.legality-5);
the block is the authoritative list, [receiver groups included](#spec.attributes.the-attribute-table.legality-6), and each reserved entry takes only a
`meta::Any` receiver:

```text
pub attribute inline(self: meta::Fun);
pub attribute no_inline(self: meta::Fun);
pub attribute cold(self: meta::Fun);
pub attribute deprecated<I: meta::Named>(self: I, note: String, since: Option<String> := None);
pub attribute must_use<I: MustUseTarget>(self: I, note: Option<String> := None);
pub attribute doc<I: meta::Any>(self: I, text: String);
pub attribute repeatable(self: meta::ComptimeFun);
pub attribute std_only(self: meta::ComptimeFun);         // std-only itself, without the mark
@std_only pub attribute native<I: meta::Native>(self: I);
@repeatable pub attribute drops_only(self: meta::Fun, param: meta::TypeParam);   // once per type parameter
pub attribute repr<I: meta::Any>(self: I);               // and every other reserved entry
// each lang key: @std_only pub attribute, receiver only (Lang Items)

pub aspect MustUseTarget {}
extend meta::Fun: MustUseTarget;
extend meta::AspectFun: MustUseTarget;
extend meta::Struct: MustUseTarget;
extend meta::Enum: MustUseTarget;
// std::meta's groups (Any, Named, Item, Member, Native): the Kinds of Item tables
```

[Each entry of `std::lang` is identified by its name there](#spec.attributes.the-attribute-table.legality-7) when declarations are registered, before any
name is resolved, so the standard library can use `@native` and `@std_only` on its own declarations.

[`@inline` and `@no_inline` on one function](#spec.attributes.the-attribute-table.legality-2) are rejected with
`T0060`. [An attribute marked `@std_only` used outside the standard
library](#spec.attributes.the-attribute-table.legality-3) is rejected with `T0045`; `@std_only` is itself std-only.

[A reserved attribute is rejected with `T0061`](#spec.attributes.the-attribute-table.legality-4) as soon as its path
resolves, before the names in its arguments and turbofish are resolved and before its receiver or arguments are
checked. Reserving a name keeps it from being taken before the feature that will define it.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.attributes.the-attribute-table.legality-1}

The compiler's attributes are those declared in `std::lang`, each with the meaning its row in the attribute table gives. A compiler attribute runs no code: the compiler reads its validated arguments.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0095](../../../rfcs/3-integrated/rfc-0095-attributes-and-metadata.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.the-attribute-table.legality-2}

A function carrying both `@inline` and `@no_inline` is rejected with `T0060`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.the-attribute-table.legality-3}

An application outside the standard library of an attribute whose declaration carries `@std_only`, and any use of `@std_only` outside it, is rejected with `T0045`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.the-attribute-table.legality-4}

An application of a reserved attribute (`@inherited`, `@allow`, `@warn`, `@deny`, `@repr`, `@extern`, `@test`) is rejected with `T0061` once its path resolves, before its turbofish and arguments are resolved or checked.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.the-attribute-table.legality-5}

`std::lang` declares exactly the compiler attributes of the attribute table and the lang keys. Each
compiler attribute is declared as the block of this section declares it: `pub`, with its signature and
the attributes on its declaration; `@std_only` is on `native` and every lang key, and on no other. A
missing, extra or differently declared entry is an error when the standard library is loaded.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.the-attribute-table.legality-6}

Every receiver group has exactly the implementations that the block of this section gives for
`std::lang`'s own groups (`MustUseTarget`) and the [Kinds of Item](index.md#kinds-of-item) tables give
for the kinds' groups (`Any`, `Named`, `Item`, `Member`, `Native`), whether or not a signature names
the group. A missing or extra implementation is an error when the standard library is loaded.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.the-attribute-table.legality-7}

The kinds of item and their groups are declared in `std::lang`, and `std::meta` only re-exports them.
Each entry of `std::lang` is identified by its name there when declarations are registered, before
names are resolved.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Must-Use and Deprecation

[`@deprecated` warns at each use of the declaration outside its declaring
module](#spec.attributes.must-use-and-deprecation.legality-1), with its `note` as the text. [`@must_use` on a
function warns when a call's result is discarded](#spec.attributes.must-use-and-deprecation.legality-2) by an
expression statement; on a type it reads the result's type, so any expression statement whose value
has that type warns, whatever produced it. `let _ := check();` is an explicit discard and does not
warn. Neither warning can be silenced: `@allow`, `@warn` and `@deny` are reserved.

[A call to an aspect method consults the aspect's declaration of the
method](#spec.attributes.must-use-and-deprecation.legality-3), whatever the call's form: method syntax,
[aspect-qualified](../functions/calls.md), through a bound or through `dyn`. When the implementation
is known where the call is checked, a concrete receiver type, the implementation's method is consulted
too. Each consulted declaration gives its own deprecation warning when the call is outside that
declaration's module. A discarded result gives one must-use warning, even when the callee and the
result's type both carry `@must_use`.

<!-- doc-example: skip reason="pending: metel-core#2566 attributes are not yet implemented" -->
```metel
// shapes.mtl
pub aspect A { @deprecated("use new_m") fun m(&self); }
pub struct S {}
extend S: A { fun m(&self) { } }

// main.mtl
import shapes::{A, S};
fun g<T: A>(t: &T) { t.m(); }   // warns once: the slot is deprecated
fun main() { S().m(); }          // warns once: the slot; the impl's method is not deprecated
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.attributes.must-use-and-deprecation.legality-1}

Each use, outside the declaring module, of a declaration carrying `@deprecated` produces a warning whose text is its `note`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.must-use-and-deprecation.legality-2}

An expression statement whose value is the result of a call to a function carrying `@must_use`, or whose type carries `@must_use`, produces a warning. A `let _ :=` binding is an explicit discard and produces none.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.must-use-and-deprecation.legality-3}

A call to an aspect method consults the method's declaration in the aspect, and, when the implementation is known where the call is checked, the implementation's method as well; through a bound or `dyn` only the aspect's declaration is consulted. Each consulted declaration carrying `@deprecated` produces a warning under the conditions of legality-1. `@must_use` applies when any consulted declaration or the result's type carries it, under the conditions of legality-2, and produces one warning.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Documentation Comments

[A comment starting with `///` documents the item that follows](#spec.attributes.documentation-comments.legality-1).
Consecutive `///` lines form one text, read as an application of `std::lang`'s `doc` attribute, by
identity, so no `doc` in scope changes it. A `///` comment attaches wherever `@doc` may be written, a
parameter, field or variant included. [A `///` comment with no such target after
it](#spec.attributes.documentation-comments.legality-2) is rejected with `T0059`, so documentation is never dropped
silently, and [an item with both `///` and `@doc`](#spec.attributes.documentation-comments.legality-3) is rejected
with `T0060`. Ordinary `//` comments are unchanged.

<!-- doc-example: skip reason="pending: metel-core#2566 attributes are not yet implemented" -->
```metel
/// A point in the plane.
pub struct Point {
    /// The horizontal coordinate.
    x: i64,
    y: i64,
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.attributes.documentation-comments.legality-1}

A sequence of consecutive comments starting with `///` is an application of the standard library's `doc` attribute, identified by its declaration, with the comments' text, to the item, member or parameter that follows.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.documentation-comments.legality-2}

A `///` comment not followed by a position that may carry `@doc` is rejected with `T0059`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.documentation-comments.legality-3}

An item carrying both a `///` comment and an `@doc` application is rejected with `T0060`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

