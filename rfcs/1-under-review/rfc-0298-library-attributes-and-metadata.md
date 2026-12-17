---
id: rfc-0298
title: "Library Attributes and Metadata"
date: '2026-12-17'
status: under-review
bucket: extended
tracking: 'https://github.com/metel-lang/metel-core/issues/934'
---

> **Split from RFC-0095 (language owner, 2026-12-17).** RFC-0095 keeps the attribute form and the compiler's
> attributes, integrated in v0.18.0. This RFC holds what needs comptime evaluation (RFC-0132): comptime calls with `@`,
> comptime methods, library attributes, and the metadata model. Its text is the design RFC-0095 recorded on 2026-12-15,
> 2026-12-16 and 2026-12-17, accepted in substance by the language owner as part of RFC-0095; it is under review
> because it cannot be integrated before RFC-0132, in v0.19.0's stage Comptime. Section numbers of RFC-0095 cited in
> earlier reviews map here: its section 1's comptime calls to section 1, section 2 to section 2, section 8 to section 3,
> section 8a to section 4.

## Summary

Two rules, on RFC-0095's attribute form:

1. **`@f(args)` invokes a comptime function** (RFC-0132), in any code; the call is evaluated when the program is
   compiled.
2. **A library attribute maps the item it annotates to the same item with its metadata appended.** It is declared with
   `attribute`, a sugar for a comptime function whose receiver is the item, or written as that function directly.
   Derivations read the metadata with `field.@get(display::rename)`.

```metel
pub attribute skip(self: meta::Field);
pub attribute rename(self: meta::Field, name: String);

struct User {
    id: i64,
    @display::skip
    password_hash: String,
    @display::rename("full name")
    name: String,
}

let n: u64 := @bits_for(1000);       // a comptime function invoked in an expression
```

The compiler's attributes (RFC-0095 section 2) are the bodyless case of this model.

---

## Motivation

Derivations need metadata. A `derives Display` that should skip a field, or a serializer that should rename one, needs
per-field configuration next to the field. Rust's derive macros read sibling attributes (`#[serde(rename = "..")]`);
Java, C# and Kotlin read annotations by reflection. Metel's derivations (RFC-0207, RFC-0238) read them through comptime
reflection.

An attribute declaration would be a second kind of compile-time function: typed parameters, arguments known at compile
time, a value. Metel already has comptime functions (RFC-0132). Making an attribute one of them leaves one mechanism,
and the item it annotates becomes an ordinary parameter, the receiver, which is what lets an attribute body check the
item it is attached to.

---

## Proposal

### 1. `@f(args)` invokes a comptime function

```text
ComptimeCall       → "@" Path Turbofish? "(" Arguments? ")"                  // in an expression
ComptimeMethodCall → Expr "." "@" QualifiedName Turbofish? "(" Arguments? ")"
```

RFC-0095's `Attribute` form applies an attribute; these forms call any other comptime function.

- **Two forms, one per function.** An attribute (a comptime function from an item to `meta::With<K, M>`, section 2) is applied only
  in attribute position, by the `Attribute` form; any other comptime function is called only in an expression, by the
  `ComptimeCall` form. The declaration decides which form a function takes, so each function has one spelling. Which
  production applies at a given `@` is decided as RFC-0095 section 4 says. *(Language owner, 2026-12-16.)*

- **A comptime function is always invoked with `@`,** wherever the call is: run-time code, attribute position, or
  inside compile-time code. A call without `@` to a comptime function is an error that suggests it. `@` marks the
  callee's kind, not the stage of the context, so a call is spelled the same everywhere (as Rust's `!` marks a macro at
  every call). An ordinary function called from compile-time code is written plainly: it is not a comptime function,
  and the enclosing `comptime fun` or `comptime let` already says the context is compile time.
- **Comptime methods** are invoked as `value.@name(args)`: `field.@get(display::rename)`, `self.@fields()`. The
  parentheses are required, as for every method call; turbofish and aspect qualification follow the `@`
  (`field.@get::<A>(..)`, `x.@meta::Reflect::name()`). `.@` occurs nowhere else, so the form is decided on one token.

  ```text
  ComptimeMethodCall → Expr "." "@" QualifiedName Turbofish? "(" Arguments? ")"
  ```

  *(Adversarial review, 2026-12-16: `"@" Path` alone gave no way to call a comptime method on a value. Writing calls
  plainly inside compile-time code was considered and set aside: one call would be spelled two ways by context.)*
- **Arguments** follow call syntax: positional, then named (RFC-0223), with a turbofish for inferred parameters as on
  ordinary calls (`@empty::<i64>()`). `Arguments` is the ordinary call production, as extended for every call by
  RFC-0293 (type arguments) and RFC-0175 (label arguments); until those land, a plain path is the only type argument
  (`@size_of(i64)`) and label arguments (`@index(.id)`) wait for RFC-0175 (adversarial review, 2026-12-17). Every parameter of a comptime function is static
  (RFC-0293), so an argument may be a value, a label (`@index(.id)`) or a type (`@size_of(i64)`).
- **Defaults.** A comptime call follows RFC-0248 as any call does: a final `..` uses them (`@width(..)`). In an attribute
  application unwritten parameters take their defaults (RFC-0095 section 1). A rest parameter (RFC-0247) is collected,
  not defaulted, as at every call: an open rest takes the extra positional arguments, so none gives an empty row; a
  closed rest takes them, or with none written takes its default, which is what a final `..` selects in an ordinary
  call, and without one is a width error unless its width is zero (adversarial review, 2026-12-17). Defaults are
  evaluated as RFC-0248 section 3 rules, when the attribute is applied (section 4).
- **Parentheses.** A comptime call in an expression always has them (`@pow2(12)`).
- **The first parentheses belong to the call.** A `(…)` directly after `@Path` is always the comptime call's argument
  list: `@factory(x)` passes `x` to `factory`. To call the result, write `@factory()(x)`.
- **A comptime function runs only at compile time, and may be invoked from any code**, ordinary functions included, when
  every argument is known at compile time: `@pow2(12)`, `@size_of(T)` in a generic function (evaluated per
  instantiation). A run-time argument is an error naming the parameter; code wanted at both stages is an ordinary `fun`,
  which compile-time code may call (RFC-0132). In a compile-time context, a comptime function's body, an attribute's
  body or a closure written in one, every value is known, since the evaluator runs it (RFC-0132 section 1.1), so
  `let m := n; @inner(m)` there needs nothing more. *(Seventh stage review, language owner, 2026-12-17.)*
- **Comptime calls through a local.** `let w := width;` holds a value of `width`'s own type, so `@w(..)` in an
  expression is the same call as `@width(..)`. A call through a value of a function's own type is a direct call of the
  declaration it names, resolved through aliases and re-exports: keyword arguments (RFC-0223), `..` for defaults
  (RFC-0248) and `@std_only` and `@repeatable` checks apply as to the declaration itself. This holds for every function,
  not only comptime ones; a value packed into a written function type stays positional (adversarial review,
  2026-12-16). Invoking through a generic parameter (`@a(x)` with `a: A`) needs a call aspect
  for comptime functions and is left to RFC-0132.
- **In an expression**, `@f(args)` is evaluated at compile time and its result is a constant.

### 2. Library attributes map an item to the same item with metadata appended

An attribute is a free comptime function (not a method) whose first parameter is `self: K`, where `K` is a kind of item
from `std::meta` or a type parameter with any bounds, and whose result is `meta::With<K, M>`: the same item with a value
of type `M`, its metadata, appended. Items of `std::meta` are compile-time handles, so the receiver is taken by value.
The common shape is declared with `attribute`, which is a sugar for that function:

```metel
// std::lang, the compiler's table (RFC-0249 section 1); std::attr re-exports these
pub attribute inline(self: meta::Fun);
pub attribute no_inline(self: meta::Fun);
pub attribute cold(self: meta::Fun);
pub attribute deprecated<I: meta::Named>(self: I, note: String, since: Option<String> := None);
pub attribute doc<I: meta::Any>(self: I, text: String);
```

**The three forms of the sugar**, each desugaring to a comptime function:

```metel
// 1. No body: the metadata is the record of the non-receiver parameters
pub attribute rename(self: meta::Field, name: String);
//   comptime fun rename(self: meta::Field, name: String) -> meta::With<meta::Field, .{ .name: String }> {
//       self.@with(.{ .name = name })
//   }

// 2. A body without `-> M` is a check; with `-> M`, it computes the metadata, of a named type if wanted
pub attribute must_use<I: MustUseTarget>(self: I, note: Option<String> := None) {
    if self.@return_type() == () { @compile_error("`@must_use` on a function that returns ()"); }
}
pub attribute range(self: meta::Field, lo: i64, hi: i64) -> Range {
    if lo > hi { @compile_error("empty range"); }
    Range(min = lo, max = hi)
}
//   comptime fun range(self: meta::Field, lo: i64, hi: i64) -> meta::With<meta::Field, Range> {
//       if lo > hi { @compile_error("empty range"); }
//       self.@with(Range(min = lo, max = hi))
//   }

// 3. Composition: applies other attributes, then appends its own record
pub attribute json_field(self: meta::Field, name: String) = display::rename(name), serde::key(name);
//   comptime fun json_field(self: meta::Field, name: String) -> meta::With<meta::Field, .{ .name: String }> {
//       self.@apply(display::rename, name).@apply(serde::key, name).@with(.{ .name = name })
//   }
```

- **The two primitives.** `self.@with(m)` appends the enclosing attribute's own metadata, `m: M`, and is the only way to
  produce a `meta::With<K, M>`; it may be called only in an attribute's body, on its receiver. `self.@apply(g, args..)`
  applies another attribute `g` to the receiver and returns the item, so `g`'s own checks run. The result of an
  attribute must be its receiver, the same item: only its metadata changes.
- **Compiler attributes are applied directly.** An attribute whose meaning the compiler implements (lang keys,
  `@native`, `@std_only`, `@repr`, `@inline`, `@deprecated` and the rest of RFC-0095 section 6) is applied only by writing it
  before its item; composing it, or applying it with `@apply`, is an error at the composing declaration ("`native` is
  a compiler attribute; write `@native` on the item"). The compiler reads them when names are resolved (RFC-0249
  section 1, RFC-0095 section 2), before any attribute runs. Composition and `@apply` serve library attributes. Every composed application
  is checked as a written one: its receiver type, `@std_only` and `@repeatable`, with composed uses counted on the
  item. `@std_only` is checked against the item the application reaches, so a public std attribute composing a
  std-only one, written on a user item, is `T0045` with the chain through the composer (adversarial review,
  2026-12-17). Compiler attributes take no place in the pipeline: their arguments are evaluated in the task that uses
  them (RFC-0294 section 2), whatever their position in the stack. **Metadata queries depend per key.** Whether an item
  has a compiler attribute is known at name resolution, since none can be composed or applied, so a query for one
  (`item.@get(deprecated)`) waits only for that attribute's own arguments, never for library attributes. A query for a
  library attribute waits for the item's pipeline, since any library attribute may apply another. rustc reads a
  built-in attribute directly from the item (`get_attrs(def_id, sym::repr)`) in the same way. This is Java's, C#'s and Kotlin's rule. *(v0.18.0 review, language owner, 2026-12-17.)* *(Adversarial review, 2026-12-17.)*
- **Written directly**, an attribute is a comptime function of that shape; the sugar is the common case of it, as
  `derives` is of a written impl. A comptime function whose receiver is an item but whose result is not
  `meta::With<K, M>` is not an attribute.
- **Written before an item**, `@f(args)` applies `f` with that item as `self`, and the item is the attribute's target. The
  use writes only the other arguments, and unwritten ones take their defaults (section 1): `@deprecated("use x")`.
- **The receiver type is the position check.** `@inline` before a struct is a type error: `meta::Struct` is not
  `meta::Fun`. A receiver bounded by aspects accepts every kind that implements them all, and the inferred type
  parameter is determined by the receiver (RFC-0293). The bounds may be `std::meta`'s aspects or a library's own group
  (RFC-0095 section 3). An attribute whose bounds no `std::meta` kind satisfies can never be used, and is warned about at its
  declaration. A bound list means every bound (`Item + Member` matches nothing); a union is a named group:

  ```metel
  // std::lang
  aspect MustUseTarget {}
  extend meta::Fun: MustUseTarget;
  extend meta::Struct: MustUseTarget;
  extend meta::Enum: MustUseTarget;
  extend meta::AspectFun: MustUseTarget;
  ```
- **Other comptime functions are not attributes.** A comptime function without an item receiver can only be invoked in
  an expression. Neither is a comptime method on a `std::meta` kind (`field.@get(..)`, `self.@fields()`): such methods
  are reflection operations, provided by the compiler as `@native` comptime methods.
- **An attribute is applied only in attribute position,** before its item, or by `@apply` inside another attribute. In
  an expression it may be referred to (`field.@get(display::rename)`, section 4) but not called
  (`@display::rename(f, "x")` is an error): metadata is attached only where an item is declared, so std-only attributes
  have no second route.
- **Without a body.** The sugar's first form has no body. Written directly, a comptime function has no body only if it
  is host-provided (`@native`, RFC-0249). The compiler's attributes are the bodyless form in `std::lang` (RFC-0095
  section 2); their spec row gives what the compiler does with their metadata.
- **Policies are attributes on the declaration,** receiver `ComptimeFun`:
  - `@repeatable`: the attribute may be used more than once per item.
  - `@inherited`: on an aspect's method or associated type, the attribute is also seen, through `get` and `has`, on
    each implementation's corresponding member, unless that member carries its own use (for a `@repeatable` attribute,
    the aspect's uses come first). Its receiver must accept both the aspect member's kind and the implementation
    member's (`meta::AspectFun` and `meta::Fun`, `meta::AspectType` and `meta::Type`), for instance through a group
    aspect, so `Attribute<meta::Fun>` holds by the ordinary rule and `fun.@get(note)` and `get_all` type-check on the
    implementation's member; otherwise `@inherited` is an error at the declaration naming the missing kind. C#'s
    `Inherited = true` works for the same reason: base and override are both `MethodInfo`. *(Adversarial review,
    2026-12-17.)* **Inherited metadata is the starting state** of the implementation member's pipeline, as if those
    attributes were applied first; its own attributes then run nearest first, a local non-repeatable use replacing the
    inherited one. So `self.@has(label)` during application agrees with the final view. *(Adversarial review,
    2026-12-17.)*
  - `@std_only` (RFC-0095 section 6).
  There is no retention policy: attributes exist only at compile time, and run-time reflection is not designed.
- **What a library attribute records is the declaration's `M`;** how derivations read it is section 3.

### 3. What derivations read

- **The receiver is the declaration, and its types are declared types.** A type an attribute's receiver returns
  (`self.@type_()` of a field) is the declared type expression, in which the generic parameters in scope (the item's own and
  those of enclosing declarations) appear as parameters, never instantiated: in `struct Box<T> { value: T }`, `value`'s type is "parameter `T` of `Box`". The body
  may ask whether a type is a parameter, which one, and its bounds; take a type apart into its constructor and arguments;
  and compare declared types. What needs a concrete type (`@size_of`, layout, whether the type implements an aspect beyond
  its bounds) is an error when an item parameter is involved, the rule above extended to what the body computes:

  ```text
  error: `@size_of` needs a concrete type, but `self.@type_()` is `T`, a parameter of `Box`
    note: an attribute is evaluated once for the declaration, not per instantiation
  ```

  Reflection on an instantiated type (`@typeinfo(Box<i64>)`, RFC-0092) gives concrete types (`value: i64`); the metadata
  on its fields is the declaration's, the same for every instantiation. A per-instantiation answer is computed there, or
  in generated code. This is C#'s model (constant arguments; an open generic type whose field types are parameters, a
  closed one with concrete types; the same attributes on both), and that of Java's and Kotlin's annotation processors and
  Rust's derives; Zig and C++ templates evaluate per instantiation instead, which Metel's once-checked generics rule out
  (adversarial review, 2026-12-16).
- **A derivation reads attributes; an attribute never triggers one.** That is `derives` (RFC-0207). A derivation's own
  attributes are declared, so `@serde::renam` is an error, not ignored.
- **Generated code may carry attributes** (`emit`, RFC-0094).

### 4. The metadata model: an attribute appends its metadata, looked up by the attribute function

Recorded 2026-12-15 and revised 2026-12-16 by the language owner, in RFC-0095 section 8a until the split. An attribute maps its item to the same item with its
metadata appended (section 2); the declared `M` of `meta::With<K, M>` is the metadata's type. A metadata *type* as the
attribute (`@Rename(..)`), an earlier direction, was set aside: it gave attributes two styles, types for data and
functions for behaviour.

**The function is the key: `display::rename` is a reference to that function.** A comptime function is invoked only
with `@` (section 1), so the bare name is not a call. Used as a value it has a type of its own, unique to the
declaration, with no fields (RFC-0275 section 3); it does not pack into a written function type (RFC-0293 section 8).
Reflection takes it as an ordinary generic argument, bounded by an aspect the compiler provides:

```metel
// std::meta
// Provided by the compiler for the own type of every attribute whose receiver accepts K. No user impls.
pub aspect AnyAttribute<K> {
    type Meta;                   // the M of its result meta::With<K, M>
}
pub aspect Attribute<K>: AnyAttribute<K> {}     // not @repeatable: at most one use per item
pub aspect Repeatable<K>: AnyAttribute<K> {}    // @repeatable

extend<K: Any> K {
    @native pub comptime fun get<A: Attribute<K>>(&self, attr: A) -> Option<A::Meta>;
    @native pub comptime fun get_all<A: Repeatable<K>>(&self, attr: A) -> List<A::Meta>;   // in source order
    @native pub comptime fun has<A: AnyAttribute<K>>(&self, attr: A) -> boolean;
}
```

```metel
field.@get(display::rename)                  // Option<.{ .name: String }>
field.@get(range)                            // Option<Range>
fun_decl.@has(must_use)                      // boolean

fun_decl.@get(display::rename)               // error: rename's type implements Attribute<meta::Field>, not Attribute<meta::Fun>
field.@get(|f, n| @display::rename(n))       // error: a closure's type does not implement Attribute
field.@get(len)                              // error: `len` is not an attribute

comptime fun collect<A: meta::Attribute<meta::Field>>(s: &meta::Struct, a: A) -> List<A::Meta> {
    s.@fields().filter_map(|f| f.@get(a))      // the function, passed along by reference
}
```

- **Attributes apply in order,** from the one nearest the item outward: `@a @b x` is `a(b(x))`, as decorators are.
  Within an attribute, `has` and `get` see the attributes applied before it, including those it applied with `@apply`;
  everything else sees the item's final form. `has` of a compiler attribute is the presence query of RFC-0294 section
  2: it reads only the attributes written on the item, so `@deprecated(@message())` on `f`, with `message` asking
  `f.@has(deprecated)`, is no cycle; `get` of it reads the validated arguments. *(Seventh stage review, language owner, 2026-12-17.)* Producing that form runs every attribute, so every check runs, whether or
  not anything reads the metadata: an item's attributes apply in their own task, after what their arguments and bodies
  read (its declared shape or layout, for instance), and every query with a diagnostic runs (RFC-0294 section 2). Order between different attributes is visible only to an attribute that reads
  another. A query from outside the item (another declaration reading `S`) needs `S`'s final form, so a query that
  `S`'s own attributes depend on is a query cycle, reported with its chain (RFC-0294 section 2). *(This
  replaces on-demand evaluation of metadata, 2026-12-16.)*
- **Cardinality is in the type.** `field.@get(tag)` on a `@repeatable` `tag` is a type error ("`tag` is repeatable; use
  `get_all`"); `get_all` returns every use in source order. **Source order of an application** is the position of
  the written attribute that leads to it: an attribute written on the item, or applied through composition or
  `@apply` by one written there, takes that written attribute's position, and the applications one attribute makes
  follow the order it makes them in; applications inherited from an aspect's member (`@inherited`) come after the
  item's own. So `@outer @inner`, each applying `tag`, gives `[outer's, inner's]`, whichever module declares them.
  During the pipeline `get_all` sees only the applications already made. *(Seventh stage review, language owner, 2026-12-17.)*
- **The metadata type is fixed by the declaration, by scope.** `Meta` is an associated type of the attribute's own
  type, declared by an impl the compiler provides outside the attribute's signature; the attribute's parameters (types,
  values, labels, rows) are not in scope there. A metadata type that mentions one is ill-scoped, the ordinary error for
  a type naming something outside its scope: `I` in `deprecated<I: Named>`, `T` in `tag<T>(self: meta::Field, value:
  T)` (whose uses `@tag(1)` and `@tag("one")` would give two metadata types), and `n` in
  `bytes(self: meta::Field, n: u64, data: [u8; n])`. The error is at the declaration and names the parameter. A
  parameter that does not reach `M` stays usable in the body. This is the effect of Java's, Kotlin's and C#'s
  declaration-fixed attribute types without their list of allowed element types. *(Adversarial reviews, 2026-12-16 and
  2026-12-17; the rule first named only type parameters.)*
- **Identity is in the type.** Two attributes with one signature have different types; a closure or another function is
  never confused with the attribute. A generic receiver (`deprecated<I: Named>`) gives `Attribute<K>` for every `K`
  its bound accepts.
- **No new sort and no expected-type reading.** `display::rename` means that function everywhere; `get` is an ordinary
  generic function. Treating the name as an RFC-0232 function value would lose identity (a named function used as a
  value has the erased written type, RFC-0232 rule 4) and be forbidden for static parameters (RFC-0293 section 8 before
  2026-12-16); both were changed for this, as recorded in those RFCs (adversarial review, 2026-12-16).
- **Nominal metadata is a choice.** `-> Range` names the type, with its methods; without it, the record of the
  arguments. Two attributes with one metadata type do not conflict, since the key is the function.
- **Only metadata changes, by construction.** An attribute returns its own receiver; it cannot replace the item or add
  items. Generation is RFC-0296's: comptime functions whose results written declarations bind.
- **The compiler's attributes are read the same way:** `item.@get(deprecated)` is `Option<.{ .note: String, .since: Option<String> }>`.

## Future directions

Recorded for RFC-0132's review, not part of this RFC: `@` as the compile-time prefix of other constructs. `@if` and `@match`
(which could serve as conditional compilation, dropping an untaken branch when its condition is known where the code
is checked), `@for`
over a static sequence (RFC-0174), `@let` for static bindings, `@n: u64` for static value parameters, and `@{ .. }` for
compile-time blocks, with item-level generation. Together they would retire the `comptime` keyword.

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| An attribute returning only its metadata (RFC-0095 section 8a from 2026-12-15 to 2026-12-16) | A check ran only when the metadata was read, attributes could not apply others, and reads between attributes needed on-demand evaluation; returning the item with metadata appended fixes the order. |
| `@fun` as a separate declaration form for comptime functions and attributes | Replaces `comptime fun` and is part of a larger `@` family; deferred to RFC-0132 (Future directions). |
| A separate namespace for comptime functions | No collisions between `@test` and a user's `test`, but a second kind of name lookup; collisions are rare and the error is clear. |
| Attributes as types (Java `@interface`, C# attribute classes, Kotlin `annotation class`) | Types carry data but no behaviour; an attribute carries both, and `-> M` gives its data a named type with methods (section 2). |
| A metadata type as the attribute, through a derivable `Attribute<K>` (`@Rename(..)`, RFC-0095 section 8a's earlier direction) | Two styles of attribute, types and functions; returning the metadata from the function removes the need. |

---


---

## Interactions

- **RFC-0095.** The attribute form, `std::meta`'s kinds and the compiler's attributes, whose bodyless declarations are
  this RFC's first form.
- **RFC-0132.** Comptime functions and evaluation; this RFC makes `@` their invocation form, and adds the `attribute`
  sugar for them. It cannot be integrated before RFC-0132.
- **RFC-0296** (draft). Generated declarations, Zig's model, in place of attributes that generate items.
- **RFC-0275.** A named function used as a value has a type of its own (section 3); section 4's lookup depends on it.
- **RFC-0293.** A function with static parameters is a value of its own type and does not pack into a written function
  type (section 8), which is what lets `display::rename` be passed to `get`. Every parameter of a comptime function is
  static.
- **RFC-0092.** `std::meta`'s values are what reflection returns; `typeinfo` is invoked as `@typeinfo(..)`.
- **RFC-0294.** Attribute application and metadata queries are queries (section 2 there).
- **RFC-0207, RFC-0238, RFC-0094.** Derivations read attributes; generated code may carry them.
- **RFC-0248, RFC-0247.** Default and variadic parameters of comptime functions and attributes.

---

## Open questions

1. **Order of inherited repeatable metadata.** With `tag` both `@inherited` and `@repeatable`, `@tag("slot")` on an
   aspect method and `@tag("impl")` on its implementation: section 2 says the aspect's uses come first, section 4 puts
   inherited applications after the item's own for `get_all`. One order must be chosen for what `get_all` returns, and
   stated separately from how the pipeline is seeded. *(Integration cross-check of RFC-0095, 2026-12-17.)*

The rest of the design was decided as part of RFC-0095 (2026-12-15 to 2026-12-17); what remains is integration with
RFC-0132.

---

## Decision

**Outcome:** *(pending; under review until RFC-0132 is accepted, for v0.19.0's stage Comptime)*
