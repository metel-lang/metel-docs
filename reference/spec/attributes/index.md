---
sidebar_position: 0
---

# Attributes

An attribute is written `@name` or `@name(args)` before an item. It tells the compiler something
about the item: a hint, a deprecation, documentation, or, in the standard library, which item the
compiler knows by a role. Attributes do not generate code and, except where a compiler attribute's
row says so, do not change what a program means.

> **Pending** metel-core#2566 attributes are not yet implemented; the current interpreter parses `@` only in `native(@..)`.

<!-- doc-example: skip reason="pending: metel-core#2566 attributes are not yet implemented" -->
```metel
/// Returns the origin.
@deprecated("use `Point::origin()`")
pub fun zero() -> Point { Point(x = 0, y = 0) }

@inline fun area(p: &Point) -> i64 { p.x * p.y }
```

The attributes are the compiler's: a closed set declared in the standard library and listed in
[Compiler Attributes](compiler-attributes.md). An `attribute` declaration outside the standard library
is [reserved](#spec.attributes.attribute-declarations.legality-3).

## The Attribute Form

[An attribute application is `@`, a path, and an optional argument list](#spec.attributes.the-attribute-form.legality-1):

```text
Attribute → "@" Path Turbofish? ( "(" Arguments? ")" )?
```

Arguments follow call syntax, positional and then named ([Calls](../functions/calls.md)), and each is
checked against the declared parameter's type. The parentheses may be left out when no argument is
written: `@inline`, `@must_use`. [An application is not a call
expression](#spec.attributes.the-attribute-form.legality-2): every parameter that is not written takes its default,
a parameter without a default must be written, and `..` is rejected with `T0062`, so the form has one
spelling. `@deprecated("use x")` sets `note` and leaves `since` at its default.

[`@` has no other meaning](#spec.attributes.the-attribute-form.legality-3). `@f(args)` in an expression and
`value.@name(args)` are reserved for compile-time calls and are rejected with `T0061`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.attributes.the-attribute-form.legality-1}

An attribute application is `@` followed by a path, an optional turbofish and an optional parenthesized argument list. Its arguments follow call syntax: positional arguments, then named ones.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0095](../../../rfcs/3-integrated/rfc-0095-attributes-and-metadata.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.the-attribute-form.legality-2}

Each parameter of the attribute that no argument supplies takes its default; a parameter without a default that no argument supplies is rejected with `T0004`. An argument list in an attribute may not contain `..`, which is rejected with `T0062`. Each argument is checked against its parameter's type, and one for a `meta::TypeParam` parameter by [attribute arguments](#spec.attributes.attribute-arguments.legality-3).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.the-attribute-form.legality-3}

`@` begins only an attribute application. An `@` in an expression, as `@f(args)` or `value.@name(args)`, is rejected with `T0061`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Kinds of Item

Each attribute declares which items it accepts by a *receiver kind*: one compile-time-only type per
kind of item, declared in `std::lang` and re-exported by `std::meta`, where user code names them.

| Kind | The item | Kind | The item |
|---|---|---|---|
| `Module` | a module | `Extend` | an `extend` block |
| `Import` | an `import` | `Field` | a struct or record field, or a variant's field |
| `Fun` | a function, or a method in an `extend` block | `Variant` | an enum variant |
| `Struct`, `Record`, `Enum` | a type declaration | `Param` | a function parameter |
| `Aspect` | an aspect | `Let` | a `let` or `var` statement |
| `Type` | a type alias, an opaque type, or an associated type's definition in an `extend` | `ComptimeFun` | an `attribute` declaration |
| `AspectFun` | a method declared in an aspect | `AspectType` | an associated type declared in an aspect |
| `Const` | a module-level `let` | | |

Five aspects name the usual groups:

| Aspect | Implemented by |
|---|---|
| `Item` | `Fun`, `Struct`, `Record`, `Enum`, `Aspect`, `Type`, `Const`, `Extend`, `Import`, `ComptimeFun` |
| `Member` | `Field`, `Variant`, `AspectFun`, `AspectType` |
| `Named` | `Module`, `Fun`, `Struct`, `Record`, `Enum`, `Aspect`, `Type`, `Const`, `ComptimeFun`, `Field`, `Variant`, `AspectFun`, `AspectType` |
| `Any` | every kind |
| `Native` | `Fun`, `Type`; of the `Type` items, [native declarations](../functions/native-functions.md#spec.functions.native-declarations.legality-1) accept only opaque types |

A member declared in an aspect is a requirement on every implementation, not one concrete item, so it
has a kind of its own: an attribute that needs a concrete function does not accept `AspectFun`.

[The kinds and their aspects may be written only where attributes are declared](#spec.attributes.kinds-of-item.legality-1):
in an attribute declaration's receiver, in the bounds of the type parameter that supplies it, and in
the `extend` lines that define a group. `std::meta` also declares `TypeParam`, the type of a parameter that
[names a type parameter](#spec.attributes.attribute-arguments.legality-3), written only as the whole type of a
parameter other than the receiver, with no default. Anywhere else they are rejected with `T0061`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.attributes.kinds-of-item.legality-1}

A kind of item from `std::meta`, or one of its aspects, may be written only as the receiver type of an attribute declaration, in the bounds of the type parameter that supplies the receiver, and in an `extend` that makes a kind implement an aspect; `meta::TypeParam` only as the whole type of an attribute declaration's parameter other than its receiver. Any other use is rejected with `T0061`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0095](../../../rfcs/3-integrated/rfc-0095-attributes-and-metadata.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Where Attributes Are Written

[Each position has a receiver kind](#spec.attributes.where-attributes-are-written.legality-1), and [an attribute
applies only where its receiver accepts that kind](#spec.attributes.where-attributes-are-written.legality-2):
`@inline` before a struct is rejected with `T0059`, since `Struct` is not `Fun`.

| Position | Kind | Example |
|---|---|---|
| Item declarations | `Fun`, `Struct`, `Record`, `Enum`, `Aspect`, `Type`, `Extend`, `Import`, `ComptimeFun` | `@inline fun f() { .. }` |
| Items in `extend` blocks | `Fun`, `Type` | `@cold fun fail(&self) { .. }` |
| Items in `aspect` blocks | `AspectFun`, `AspectType` | `@doc("the element type") type Item;` |
| Fields and variants | `Field`, `Variant` | `@deprecated("use name") full_name: String` |
| Parameters, the receiver included | `Param` | `fun run(@doc("print every step") verbose: boolean)` |
| Module-level `let` | `Const` | `@deprecated("use WIDTH") pub let OLD_WIDTH: u64 := 4;` |
| `let` and `var` statements | `Let` | `@doc("cached") let table := build();` |
| The module | `Module` | `@doc("Parsing utilities.");` |

Several attributes may stack before one item, on one line or several. Their order does not matter,
except that repeated uses of a repeatable attribute keep their source order. There are no brackets:
`@inline`, not `@[inline]`. Closure parameters, generic parameters and expressions carry no
attributes.

[A module attribute ends with `;`](#spec.attributes.where-attributes-are-written.legality-3) and is written in the
file header, before the first import or declaration; the `;` tells it apart from an attribute on the
first declaration.

[In a block, a run of attributes belongs to the statement that
follows](#spec.attributes.where-attributes-are-written.legality-4) when that statement is an attribute
target: an item declaration with its modifiers (`pub`, `comptime`, `copy`, an aspect property), or a
`let` or `var` statement. Each attribute is read whole, its argument list included, before the
decision. Expression statements are not attribute targets, so `@inline @doc("inner") fun inner() { .. }`
in a block is two attributes on `inner`, while `@width() - 1;` begins an expression, which is reserved
(`T0061`).

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.attributes.where-attributes-are-written.legality-1}

The kind of an attribute's item is given by its position: an item declaration by what it declares, an item in an `extend` block `Fun` or `Type`, an item in an aspect `AspectFun` or `AspectType`, a field `Field`, a variant `Variant`, a parameter of a function, method or aspect method requirement, its receiver included, `Param`, a module-level `let` `Const`, a `let` or `var` statement `Let`, and a module attribute `Module`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0095](../../../rfcs/3-integrated/rfc-0095-attributes-and-metadata.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.where-attributes-are-written.legality-2}

An attribute whose receiver does not accept the kind of the item it is written on is rejected with `T0059`. Attributes are not written on closure parameters or generic parameters; one written there is rejected with `T0059`. An `@` that begins an expression is governed by [the attribute form](#spec.attributes.the-attribute-form.legality-3).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.where-attributes-are-written.legality-3}

An attribute application followed by `;` in the file header, before the first import or declaration, annotates the module. Every attribute ending with `;` there is a module attribute.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.where-attributes-are-written.legality-4}

In a block, a sequence of attribute applications, each read with its whole argument list, annotates the following statement when that statement begins with a token that can start an attribute target: an item declaration, its modifiers included, or a `let` or `var` statement. Expression statements are not attribute targets; otherwise the first `@` begins an expression, rejected with `T0061`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Attribute Names

[`@name` resolves `name` as a path, as a function name
resolves](#spec.attributes.attribute-names.legality-1), through imports, `import .. as` and re-exports, in the
[resolution order](../modules/name-resolution.md#name-resolution-order). `std::attr`'s names are in the
prelude. The path must reach an attribute declaration by name resolution alone, never through a `let`
or a parameter, so which attributes an item carries is known once names are resolved, before anything
is evaluated.

[Attribute declarations are found only after `@`](#spec.attributes.attribute-names.legality-2): an expression, type
or pattern never finds one, so `enum Directive { inline }` with `let d: Directive := inline;` keeps
meaning the variant. After `@`, every declaration is a candidate: an unknown name is `T0003`, and a
name that resolves to something other than an attribute declaration is `T0058`. A local declaration
named like a prelude attribute shadows it, and the error names the full path that still works,
`@std::attr::inline`.

[The rules of a compiler attribute follow the declaration it resolves
to](#spec.attributes.attribute-names.legality-3), however it is spelled: after `import std::attr::doc as note;`,
`@note("..")` is `@doc`. A library declaration that happens to be named `doc` is unrelated.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.attributes.attribute-names.legality-1}

The path of an attribute application is resolved as a path in scope, by name resolution alone; a binding or parameter never supplies an attribute.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.attribute-names.legality-2}

An attribute declaration is a candidate only for the path after `@`; an expression, type or pattern does not resolve to one. A path after `@` that resolves to no declaration is rejected with `T0003`, and one that resolves to a declaration other than an attribute declaration with `T0058`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0095](../../../rfcs/3-integrated/rfc-0095-attributes-and-metadata.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.attribute-names.legality-3}

Every rule attached to a compiler attribute applies to each application whose path resolves to that attribute's declaration, whatever path or alias names it.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Attribute Arguments

[An attribute's arguments, other than those for a `meta::TypeParam` parameter, and its parameters' defaults are constant
expressions](#spec.attributes.attribute-arguments.legality-1), evaluated as a
[constant](../declarations/variables/constants.md) is. An attribute applies once per declaration, so
[its arguments may not mention a generic parameter in scope at the
item](#spec.attributes.attribute-arguments.legality-2): the item's own, an enclosing declaration's, or a generic
`Self`. Such an argument is rejected with `T0062`, naming the binder.

[A parameter of type `meta::TypeParam` names a type parameter instead](#spec.attributes.attribute-arguments.legality-3):
its argument is the name of a type parameter of the item or of an enclosing declaration, resolved in the item's
generic scope and never evaluated, as `T` in `@a(T)` for `attribute a(self: meta::Fun, p: meta::TypeParam)`. Any other argument for it is rejected with `T0062`.

An argument is computed only when a check reads it, whatever the attribute's position among the
item's attributes, so `@doc(TEXT) pub let TEXT: String := "text";` reads `TEXT` and forms no cycle
([Checking Order](../modules/module-graph.md#checking-order)).

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.attributes.attribute-arguments.legality-1}

Each argument of an attribute application, other than one for a `meta::TypeParam` parameter, and each default its declaration gives, is a constant expression, evaluated by the rules for module-level constants and typed against its parameter.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0095](../../../rfcs/3-integrated/rfc-0095-attributes-and-metadata.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.attribute-arguments.legality-2}

An attribute argument, other than one for a `meta::TypeParam` parameter, that mentions a generic parameter of the annotated item, of an enclosing declaration, or a generic `Self` is rejected with `T0062`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.attribute-arguments.legality-3}

An argument for a parameter of type `meta::TypeParam` is the name of a type parameter of the annotated item or of an enclosing declaration, and denotes that binder; it is not evaluated. Such a parameter is not the receiver and has no default. Any other argument for such a parameter is rejected with `T0062`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Attribute Declarations

The compiler's attributes are declared in the standard library without a body: [`attribute name(self:
K, params);`](#spec.attributes.attribute-declarations.legality-1) declares an attribute whose receiver `K` is a kind
of item, or a type parameter bounded by kinds' aspects and inferred from the item. A group of kinds
is an aspect that the kinds implement:

<!-- doc-example: skip reason="pending: metel-core#2566 attributes are not yet implemented" -->
```metel
pub attribute inline(self: meta::Fun);
pub attribute deprecated<I: meta::Named>(self: I, note: String, since: Option<String> := None);

pub aspect MustUseTarget {}
extend meta::Fun: MustUseTarget;
extend meta::AspectFun: MustUseTarget;
extend meta::Struct: MustUseTarget;
extend meta::Enum: MustUseTarget;
```

[An attribute may be applied to an item once](#spec.attributes.attribute-declarations.legality-2), unless its
declaration carries `@repeatable`; a second use is rejected with `T0060`, naming both. [An `attribute`
declaration anywhere but `std::lang` is rejected](#spec.attributes.attribute-declarations.legality-3) with
`T0061`, in the standard library's other modules too: only the compiler declares attributes.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.attributes.attribute-declarations.legality-1}

`attribute name<params>(self: K, params);` declares an attribute with no body. `K` is a kind of item or a type parameter whose bounds are aspects implemented by kinds; it is inferred from the annotated item. The other parameters have types and may have defaults.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0095](../../../rfcs/3-integrated/rfc-0095-attributes-and-metadata.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.attribute-declarations.legality-2}

An attribute not marked `@repeatable` is applied at most once to one item; a second application is rejected with `T0060`, naming both.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.attributes.attribute-declarations.legality-3}

An `attribute` declaration in any module other than `std::lang` is rejected with `T0061`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2566" reason="Attributes are not yet implemented in the current interpreter." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2566: Attributes are not yet implemented in the current interpreter._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Limits

Attributes do not generate code, do not replace or add items, and do not change types or ownership,
except where a compiler attribute's row in [Compiler Attributes](compiler-attributes.md) says so.
A hint can be removed without changing what a program does. Conditional compilation is not an
attribute.

## Known gaps

<!-- records:gaps -->
