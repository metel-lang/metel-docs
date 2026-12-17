---
id: rfc-0095
title: "Attributes: @ Invocation of Comptime Functions with Item Receivers"
date: '2026-07-09'
status: accepted
updated: '2026-12-16'
tracking: 'https://github.com/metel-lang/metel-core/issues/934'
bucket: extended
---

> **Status — under review (2026-12-15).** Pulled whole into `[v0.18.0] Lang items and metadata` by the language owner.
> Rewritten the same day: the sigil is `@` (decided 2026-12-15), and the text follows the current language. The
> 2026-08-23 move from `@` to `#` was made because the allocator RFCs had claimed `@`; that claim was refused on
> 2026-11-20 (metel-core#2116), and `@` is now free once native bindings become an attribute (RFC-0249, metel-core#2559).

> **Status — accepted (2026-12-15).** v0.18.0 Lang items and metadata: language owner's decisions recorded 2026-12-15

> **Revised before integration (language owner, 2026-12-15).** Attributes are not a declaration form of their own:
> `@f(args)` invokes a comptime function, and an attribute is a comptime function whose receiver is the item it
> annotates. This replaces the `attribute` declaration and its `on` clause. Lints and `@cfg` are deferred. `///` comments are read
> as `@doc`, and module attributes end with `;`, as decided earlier the same day.

> **Revised (language owner, 2026-12-16).** An attribute maps the item it annotates to the same item with its metadata
> appended: a comptime function `K -> meta::With<K, M>`. The `attribute` declaration returns as a sugar for that
> function, with the same receiver syntax and no `on` clause; it adds computed, named metadata (`-> M`), policies
> (`@repeatable`, `@inherited`) and composition (`= a(..), b(..)`). Attributes apply in order, from the one nearest the
> item, and every check runs. Attributes do not generate code; RFC-0296 proposes generated declarations instead.

## Summary

Two rules:

1. **`@f(args)` invokes a comptime function** (RFC-0132). The call is evaluated when the program is compiled.
2. **An attribute maps the item it annotates to the same item with its metadata appended.** It is declared with
   `attribute`, a sugar for a comptime function whose receiver is the item. Written before an item, `@f(args)` applies
   `f` with that item as `self`. The receiver's type, a kind of item from `std::meta`, says where the attribute may
   appear.

```metel
// a library declares its attributes; the metadata is the record of the arguments unless `-> M` says otherwise
pub attribute skip(self: meta::Field);
pub attribute rename(self: meta::Field, name: String);

struct User {
    id: i64,
    @display::skip
    password_hash: String,
    @display::rename("full name")
    name: String,
}

/// Returns the origin.
@deprecated("use `Point::origin()`")
pub fun zero() -> Point { Point(x = 0, y = 0) }

let n: u64 := @bits_for(1000);       // a comptime function invoked in an expression
```

- **One syntax** for compiler hints, deprecation, representation, std's lang items and native
  bindings, metadata that derivations read, and compile-time calls.
- **One model.** An attribute is a comptime function, imported and resolved like a function; `attribute` is a sugar
  for the common shape, and the function may be written directly. An unknown attribute is an unresolved name.
- **Positions are types.** An attribute used where its receiver type does not fit is a type error.
- **Attributes do not change what a program means**, except the compiler's own whose spec rows say they do (`@repr`,
  the lang items, `@native`).

---

## Motivation

Directives accumulate as keywords (`native(@..)`, the aspect properties `declared`, `derivable`, `implicit`), as magic
names that the compiler matches by spelling (RFC-0249 motivation 2), or as comments. Each new one is a grammar change and an
exception.

Derivations need metadata. A `derives Display` that should skip a field, or a serializer that should rename one, needs
per-field configuration next to the field. Rust's derive macros read sibling attributes (`#[serde(rename = "..")]`); Java,
C# and Kotlin read annotations by reflection. Metel's derivations (RFC-0207, RFC-0238) will read them through comptime
reflection.

An attribute declaration would be a second kind of compile-time function: typed parameters, arguments known at compile
time, a value. Metel already has comptime functions (RFC-0132). Making an attribute one of them leaves one mechanism, and
the item it annotates becomes an ordinary parameter, the receiver, which is what lets a later attribute body check the
item it is attached to.

---

## Proposal

### 0. What v0.18.0 integrates

*(v0.18.0 review, language owner, 2026-12-17.)* v0.18.0 is a spec release, and comptime evaluation (RFC-0132), function own types (RFC-0275) and parameter
stages (RFC-0293) are decided in v0.19.0. So v0.18.0 integrates the part of this RFC that needs none of them, as Rust
stabilized its built-in attributes years before procedural macros and C# had attributes long before source generators:

- **Integrated in v0.18.0:** the attribute form and its resolution (sections 1, 4 and 5, without `@f(args)` in
  expressions); the compiler's attributes (section 6), including `std::lang`'s keys, `@native`, `@std_only`,
  `@repeatable` and `@deprecated`; and RFC-0249 whole.
- **Reserved, integrated with RFC-0132 in v0.19.0:** declaring library attributes (the `attribute` form and attributes
  written as comptime functions), `@f(args)` in expressions and `value.@name(args)`, `get`, `get_all` and `has`,
  composition, `@apply`, `@inherited`, and section 8a's metadata model. The spec reserves their syntax: using one is an
  error, "library attributes are not yet supported". The text of sections 2, 3 and 8a is the recorded design.
- **Rest parameters in attributes** wait for RFC-0247's integration; until then an attribute may not declare one.

### 1. `@f(args)` invokes a comptime function

```text
Attribute      → "@" Path Turbofish? ( "(" Arguments? ")" )?   // before an item, or a module attribute ending with `;`
ComptimeCall   → "@" Path Turbofish? "(" Arguments? ")"         // in an expression
```

- **Two forms, one per function.** An attribute (a comptime function from an item to `meta::With<K, M>`, section 2) is applied only
  in attribute position, by the `Attribute` form; any other comptime function is called only in an expression, by the
  `ComptimeCall` form. The declaration decides which form a function takes, so each function has one spelling. Which
  production applies at a given `@` is decided as section 4 says. *(Language owner, 2026-12-16.)*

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
- **Defaults.** A comptime call follows RFC-0248 as any call does: a final `..` uses them (`@width(..)`). An attribute
  application is not a call expression but a form of its own, which desugars to the call of the attribute with the item
  as receiver, the written arguments, and every unwritten parameter at its default: `@deprecated("use x")` is
  `deprecated` with `note = "use x"` and `since` at its default, and `@deprecated("use x", since = Some(value = "0.18"))`
  writes both. A parameter without a default must be written. A rest parameter (RFC-0247) is collected, not defaulted,
  as at every call: an open rest takes the extra positional arguments, so none gives an empty row; a closed rest takes
  them, or with none written takes its default, which is what a final `..` selects in an ordinary call, and without
  one is a width error unless its width is zero (adversarial review, 2026-12-17). `..` in an attribute is an error with a fix-it removing
  it, so the form has one spelling. The desugared call cannot be written by hand (section 2). Defaults are evaluated as
  RFC-0248 section 3 rules, when the attribute is applied (section 8a). *(Language owner, 2026-12-16; this replaces `..` in
  attributes. Option parameters, RFC-0295, stay an open proposal for ordinary functions.)*
- **Parentheses** may be left out only in an attribute with no written argument (`@inline`, `@must_use`). A comptime
  call in an expression always has them (`@pow2(12)`).
- **The first parentheses belong to the call.** A `(…)` directly after `@Path` is always the comptime call's argument
  list: `@factory(x)` passes `x` to `factory`. To call the result, write `@factory()(x)`.
- **A comptime function runs only at compile time, and may be invoked from any code**, ordinary functions included, when
  every argument is known at compile time: `@pow2(12)`, `@size_of(T)` in a generic function (evaluated per
  instantiation). A run-time argument is an error naming the parameter; code wanted at both stages is an ordinary `fun`,
  which compile-time code may call (RFC-0132).
- **An attribute is applied by name.** The path of an attribute application must resolve, by name resolution alone, to
  an attribute declaration: through imports, `import .. as` and re-exports, never through a `let`, a `comptime let` or a
  parameter. Which attributes an item carries is then known once names are resolved, before anything is evaluated.
  `let r := display::rename; @r("x") struct S {}` is an error suggesting `import display::rename as r;`. This is the
  rule of Java, C#, Kotlin, Swift and Rust; attribute values remain keys for reflection (section 8a). *(Adversarial
  review, 2026-12-17.)*
- **Comptime calls through a local.** `let w := width;` holds a value of `width`'s own type, so `@w(..)` in an
  expression is the same call as `@width(..)`. A call through a value of a function's own type is a direct call of the
  declaration it names, resolved through aliases and re-exports: keyword arguments (RFC-0223), `..` for defaults
  (RFC-0248) and `@std_only` and `@repeatable` checks apply as to the declaration itself. This holds for every function,
  not only comptime ones; a value packed into a written function type stays positional (adversarial review,
  2026-12-16). Invoking through a generic parameter (`@a(x)` with `a: A`) needs a call aspect
  for comptime functions and is left to RFC-0132.
- **In an expression**, `@f(args)` is evaluated at compile time and its result is a constant. This needs comptime
  evaluation (RFC-0132, v0.19.0); until then only the attribute uses of section 2 and host-provided comptime functions
  exist.
- **`@` has no other meaning.** After `native(@..)` becomes `@native` (RFC-0249), `@` appears only in these two forms and in comptime method calls. The
  grammar's `NativeBinding` rule is removed.

### 2. Attributes map an item to the same item with metadata appended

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
  `@native`, `@std_only`, `@repr`, `@inline`, `@deprecated` and the rest of section 6) is applied only by writing it
  before its item; composing it, or applying it with `@apply`, is an error at the composing declaration ("`native` is
  a compiler attribute; write `@native` on the item"). The compiler reads them when names are resolved (RFC-0249
  section 1), before any attribute runs. Composition and `@apply` serve library attributes. Every composed application
  is checked as a written one: its receiver type, `@std_only` and `@repeatable`, with composed uses counted on the
  item. `@std_only` is checked against the item the application reaches, so a public std attribute composing a
  std-only one, written on a user item, is `T0045` with the chain through the composer (adversarial review,
  2026-12-17). Compiler attributes take no place in the pipeline: their arguments are evaluated in the task that uses
  them (RFC-0294 section 2), whatever their position in the stack. **Metadata queries depend per key.** Whether an item
  has a compiler attribute is known at name resolution, since none can be composed or applied, so a query for one
  (`item.@get(deprecated)`) waits only for that attribute's own arguments, never for library attributes. A query for a
  library attribute waits for the item's pipeline, since any library attribute may apply another. rustc reads a
  built-in attribute directly from the item (`get_attrs(def_id, sym::repr)`) in the same way. {S} This is Java's, C#'s and Kotlin's rule. *(Adversarial review, 2026-12-17.)*
- **Written directly**, an attribute is a comptime function of that shape; the sugar is the common case of it, as
  `derives` is of a written impl. A comptime function whose receiver is an item but whose result is not
  `meta::With<K, M>` is not an attribute.
- **Written before an item**, `@f(args)` applies `f` with that item as `self`, and the item is the attribute's target. The
  use writes only the other arguments, and unwritten ones take their defaults (section 1): `@deprecated("use x")`.
- **The receiver type is the position check.** `@inline` before a struct is a type error: `meta::Struct` is not
  `meta::Fun`. A receiver bounded by aspects accepts every kind that implements them all, and the inferred type
  parameter is determined by the receiver (RFC-0293). The bounds may be `std::meta`'s aspects or a library's own group
  (section 3). An attribute whose bounds no `std::meta` kind satisfies can never be used, and is warned about at its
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
  an expression it may be referred to (`field.@get(display::rename)`, section 8a) but not called
  (`@display::rename(f, "x")` is an error): metadata is attached only where an item is declared, so std-only attributes
  have no second route.
- **Without a body.** The sugar's first form has no body. Written directly, a comptime function has no body only if it
  is host-provided (`@native`, RFC-0249). The compiler's attributes (section 6) are declared with the sugar; their spec
  row gives what the compiler does with their metadata.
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
  - `@std_only` (section 6).
  There is no retention policy: attributes exist only at compile time, and run-time reflection is not designed.
- **What a library attribute records is the declaration's `M`;** how derivations read it is section 8.

### 3. `std::meta`: the kinds of item

`std::meta` declares one compile-time-only type per kind of item, and aspects for the usual groups:

| Type | The item | Type | The item |
|---|---|---|---|
| `Module` | a module (section 4) | `Extend` | an `extend` block |
| `Import` | an `import` | `Field` | a struct or record field, or a variant's field |
| `Fun` | a function, or a method in an `extend` block: one concrete function | `Variant` | an enum variant |
| `Struct`, `Record`, `Enum` | a type declaration | `Param` | a function parameter |
| `Aspect` | an aspect | `Let` | a `let` or `var` statement |
| `Type` | a type alias, an opaque type, or an associated type's definition in an `extend` | `ComptimeFun` | a comptime function, for attributes on attributes |
| `AspectFun` | a method declared in an aspect: a requirement, or a default body generic over `Self` | `AspectType` | an associated type declared in an aspect |

| Aspect | Implemented by |
|---|---|
| `Item` | `Fun`, `Struct`, `Record`, `Enum`, `Aspect`, `Type`, `Extend`, `Import`, `ComptimeFun` |
| `Member` | `Field`, `Variant`, `AspectFun`, `AspectType` |
| `Named` | the kinds other code refers to by name: `Module`, `Fun`, `Struct`, `Record`, `Enum`, `Aspect`, `Type`, `ComptimeFun`, `Field`, `Variant`, `AspectFun`, `AspectType` |
| `Any` | every kind |

The types are static by sort (RFC-0293): they exist only at compile time, and so does every value whose type mentions
one, closures taking or capturing one included (RFC-0132 section 1.1, item 7). This RFC needs only their names and the
aspects. Their methods (`self.@return_type()`, `self.@fields()`) are the reflection API that RFC-0092 defines, so reflection
and attributes share one model of an item. A library that needs another group declares its own aspect and implements it
for the kinds it accepts.

### 4. Where attributes are written

| Position | Receiver | Example |
|---|---|---|
| Item declarations | `Fun`, `Struct`, `Record`, `Enum`, `Aspect`, `Type`, `Extend`, `Import`, `ComptimeFun` | `@inline fun f() { .. }` |
| Items inside `extend` blocks | `Fun`, `Type` | `@native fun to_string(&self) -> String;` |
| Items inside `aspect` blocks | `AspectFun`, `AspectType` | `@doc("the element type") type Item;` |
| Fields and variants | `Field`, `Variant` | `@display::skip password_hash: String` |
| Parameters (below) | `Param` | `fun run(@cli::flag("verbose") verbose: boolean)` |
| `let` and `var` statements | `Let` | `@doc("cached for the whole run") let table := build();` |
| The module: at the top of the file, before its imports, each ending with `;` | `Module` | `@doc("Parsing utilities.");` |

- **Aspect members are their own kinds.** An item declared in an aspect is a requirement on every implementation, not one
  concrete item, so an attribute that needs a concrete item (`@inline`, `@cold`, `@native`) does not accept it, by its
  receiver type alone. `@doc`, `@deprecated` and `@must_use` accept aspect methods. *(Adversarial review, 2026-12-16.)*
- **Which parameters.** Parameters of functions, methods and comptime functions, including the receiver (`self`,
  `&self`, `&var self`), and of an aspect's method requirements (an implementation does not inherit them). Not closure
  parameters: a closure is an expression, and attributes are not written on expressions. Not generic parameters, in
  this RFC; a later RFC may add a kind for them.
- **Before the item.** Several attributes may stack, on one line or one per line; their order does not matter, except that repeated uses of one
  `@repeatable` attribute keep their source order (section 8a).
- **No brackets.** `@inline`, not `@[inline]`.
- **Attribute or expression: decided for the whole stack.** In a block, a run of attributes, each scanned with the full
  `Attribute` production (its greedy argument list, or none), is attributes when what follows begins an attribute
  target: the FIRST set of `AttributeTarget`, the nonterminal for what may carry attributes (item declarations with
  their modifiers, such as `pub`, `comptime`, class keywords like `copy` and `linear`, aspect properties like
  `declared`; `let` and `var` statements; and fields, variants and parameters in their own lists), not a list kept
  here. Expression statements are not targets, so `@width() - 1;` and `@factory()(x);` are expressions, and
  `@compile_error("..");` stays a statement. Otherwise the first `@` begins an expression. This is how C# decides
  between an attribute list and a collection expression (adversarial review, 2026-12-17; the FIRST set of
  `Declaration`, which includes expression statements, was used before). A contextual word that could also be
  an identifier is unambiguous, since an expression is never directly followed by an identifier without `;`; so
  `@doc("point") copy struct Point { x: i64 }` in a block is an attribute on `Point` (adversarial review, 2026-12-16). So `@inline @doc("inner") fun inner() { .. }` in a
  block is two attributes on `inner`. Two expressions cannot follow each other without `;`, so no statement is lost.
  Attributes are not written on expressions or expression statements. A parameter list has no expression statements, so
  attributes on parameters are never ambiguous.
- **A module attribute ends with `;`** because it annotates no following item; the `;` tells it apart from an attribute on
  the first declaration.
- **The header takes precedence.** A module may contain statements, so `@path(args);` at the top of a file could also
  be an expression statement. Every attribute ending with `;` before the first import or declaration, scanned with the full
  `Attribute` production, is a module attribute. A
  comptime call meant as a statement there fails the receiver check, and the error says to put it after the imports or
  write `let _ := @f(x);`. *(Adversarial review, 2026-12-16.)*

### 5. Names

- **Ordinary resolution.** `@name` resolves `name` as a path in scope, like a function name. `std::attr` is in the prelude.
  A library's attributes are imported with `import`, and `@display::skip` is `skip` from the module that `display` names.
- **Unknown names** are `T0003`. A name that resolves to something other than a comptime function is an error that says
  so.
- **Shadowing.** A local declaration named like a prelude attribute shadows it; `@inline` then names the local declaration
  and, if that is not a comptime function, is an error. The error names the local and the attribute's full path, which
  still works: `@std::attr::inline`.
- **Checks follow the resolved declaration, not the name.** Rules attached to a std attribute (`T0045` for std-only
  attributes, the meaning of a compiler attribute) apply to an invocation whose name resolves to that declaration,
  however it is spelled: `import std::attr::native as host;` then `@host` is `@native`, and is `T0045` outside std. A
  library's own attribute named `native` is unrelated to `std::attr::native`.
- **`///` resolves by full path.** A documentation comment is read as `@std::attr::doc("..")`, so no `doc` in scope
  changes it (section 6b). *(Adversarial review, 2026-12-16.)*

### 6. The compiler's attributes

| Attribute | Receiver | Meaning | Owner |
|---|---|---|---|
| `@inline`, `@no_inline`, `@cold` | `Fun` | A hint; never changes behaviour. `@inline` and `@no_inline` on one function is an error | this RFC |
| `@must_use`, `@must_use(note = Some(..))` | `Fun`, `AspectFun`, `Struct`, `Enum` (a group in `std::attr`, section 2) | Warns when a result is discarded | this RFC |
| `@deprecated(note)`, `@deprecated(note, since = Some(..))` | `Named` | Warns at each use outside the declaring module | this RFC |
| `@doc(text)` | `Any` | Documentation; `///` comments are read as it (section 6b) | this RFC |
| `@repeatable` | `ComptimeFun` | The attribute may be used more than once per item | this RFC |
| `@inherited` | `ComptimeFun` | The attribute on an aspect's member is also seen on each implementation's member (section 2) | this RFC |
| `@std_only` | `ComptimeFun` | The attribute may be used only in std (`T0045` elsewhere) | this RFC |
| `@allow`, `@warn`, `@deny` | | Reserved; lints are deferred (section 6a) | a lint RFC |
| `@repr(..)` | `Struct`, `Enum` | Representation | Layout and representation (#2515) |
| `@lang::copy`, `@lang::option`, .. | per key | The compiler knows the item as that lang item | RFC-0249 |
| `@native` | `Fun`, `Type`, `ComptimeFun` | The host provides the item | RFC-0249 |
| `@extern(abi)` | `Fun` | Foreign function interface | Interop (RFC-0027, v0.20.0) |
| `@test` | `Fun` | A test function | reserved |

The compiler's attributes are declared in `std::lang`, the compiler's table, and identified there by name (RFC-0249
section 1); `std::attr`, in the prelude, re-exports those user code writes. Attributes only std may use (the lang items,
`@native`) are marked `@std_only`; using one outside std is `T0045`, as
RFC-0212 section 3 rules for std-only features today. `@std_only` is itself std-only by this rule, not by marking its
own declaration, which is plain; a user attribute marked `@std_only` is `T0045`.

**Which declarations a call consults.** `@deprecated` and `@must_use` apply to every call that resolves to the
declaration carrying them. A call to an aspect method resolves to the aspect's slot (its declaration of the method)
whatever its form: method syntax, aspect-qualified (RFC-0259), through a bound or through `dyn`. When the impl is known
where the call is checked (a concrete receiver type, as in `s.m()` or `s.A::m()`), the call also resolves to the impl's
method (RFC-0228), and that method's attributes apply too; through a bound or `dyn` only the slot's do, and nothing is
reported per instantiation. Each annotated declaration gives its own `@deprecated` warning; `@must_use` applies if either
carries it, and a discarded result warns once. *(Adversarial review, 2026-12-16.)*

```metel
aspect A { @deprecated("use new_m") fun m(&self); }
extend S: A { fun m(&self) { .. } }
s.m(); s.A::m();                     // warn: the slot is deprecated
fun g<T: A>(t: &T) { t.m(); }        // warns once, at this call
```

#### 6a. Lints are deferred

Metel has no lint mechanism and none is designed, so this RFC does not specify lints. `@allow`, `@warn` and `@deny` are
reserved in `std::attr`, and using one is an error until a lint RFC defines them. The planned direction, decided
2026-12-15, is that lints are declared in std and resolved as names, so a misspelled lint is an error. `@deprecated` and
`@must_use` produce warnings, which cannot be silenced until lints exist.

#### 6b. Documentation comments

A comment starting with `///` documents the item, field or variant that follows. Consecutive `///` lines form one text,
read as `@std::attr::doc("..")` with that text, resolved by full path (section 5). `@doc` stays available for documentation that generated code carries; both on one
item is an error. Ordinary `//` comments are unchanged.

### 7. Conditional compilation is excluded

Conditional compilation is not part of this RFC (language owner, 2026-12-15). It needs its own design: it runs before
names are resolved, so it cannot be an ordinary comptime function, and a compile-time `if` at item level (Future
directions) may serve instead of an attribute. `cfg` is not reserved.

### 8. Values and reflection: open, decided in v0.19.0

What a library attribute leaves on its item, and how a derivation reads it, needs comptime evaluation (RFC-0132) and
reflection (RFC-0092). It is decided with them in v0.19.0. Fixed now, whatever model is chosen:

- **Arguments do not mention a generic parameter in scope at the annotated item.** An attribute is evaluated once per
  declaration, so neither its arguments nor the defaults they select may depend on an uninstantiated generic parameter:
  the item's own, an enclosing declaration's (function, struct, enum, extend block, aspect), or a generic `Self`. Each of
  these is an error naming the binder, and reflection sees one value for every instantiation:

  ```metel
  @repr(align = @size_of(T)) struct S<T> { .. }                // T of S
  fun outer<T>(x: T) { @tag(@size_of(T)) let y := x; }          // T of outer
  struct Box<T> { @align_hint(@size_of(T)) value: T }           // T of Box
  aspect Shape { @doc_size(@size_of(Self)) fun area(&self) -> f64; }   // Self of Shape
  ```

  *(Adversarial review, 2026-12-16; the rule named only the item's own parameters.)*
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
- **Arguments until comptime exists** are literals, enum variants, labels, types and paths to constants. Afterwards, any
  comptime expression.
- **A derivation reads attributes; an attribute never triggers one.** That is `derives` (RFC-0207). A derivation's own
  attributes are declared, so `@serde::renam` is an error, not ignored.
- **Generated code may carry attributes** (`emit`, RFC-0094).

#### 8a. Leading direction: an attribute appends its metadata, looked up by the attribute function

Recorded 2026-12-15 and revised 2026-12-16 by the language owner. An attribute maps its item to the same item with its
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
  everything else sees the item's final form. Producing that form runs every attribute, so every check runs, whether or
  not anything reads the metadata: an item's attributes apply in their own task, after what their arguments and bodies
  read (its declared shape or layout, for instance), and every declaration's tasks run (RFC-0294 section 2). Order between different attributes is visible only to an attribute that reads
  another. A query from outside the item (another declaration reading `S`) needs `S`'s final form, so a query that
  `S`'s own attributes depend on is a checking-task cycle, reported with its chain (RFC-0294 section 2). *(This
  replaces on-demand evaluation of metadata, 2026-12-16.)*
- **Cardinality is in the type.** `field.@get(tag)` on a `@repeatable` `tag` is a type error ("`tag` is repeatable; use
  `get_all`"); `get_all` returns every use in source order.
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

### 9. What attributes cannot do

- **Generate code.** Code generation is comptime's (`emit`) or a derivation's, and RFC-0296 proposes declarations
  whose types or implementations a comptime function computes. `@derive` does not exist.
- **Change types or ownership**, except where their spec row says so (`@repr`, the lang items, `@native`). A hint
  can be removed without changing what a program does.
- **Act as macros.** An attribute cannot replace its item or add items; it appends metadata and may apply other
  attributes (section 2). Generated items are named by written declarations (RFC-0296).

---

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
| An `attribute` declaration with an `on` clause (this RFC until 2026-12-15) | `on` duplicates what a receiver type expresses. The `attribute` keyword returned on 2026-12-16 as a sugar for a comptime function, with the receiver written as a parameter. |
| An attribute returning only its metadata (section 8a from 2026-12-15 to 2026-12-16) | A check ran only when the metadata was read, attributes could not apply others, and reads between attributes needed on-demand evaluation; returning the item with metadata appended fixes the order. |
| `@fun` as a separate declaration form for comptime functions and attributes | Replaces `comptime fun` and is part of a larger `@` family; deferred to RFC-0132 (Future directions). |
| A separate namespace for comptime functions | No collisions between `@test` and a user's `test`, but a second kind of name lookup; collisions are rare and the error is clear. |
| `#name` (this RFC from 2026-08-23 to 2026-12-15) | Chosen only because the allocator RFCs had claimed `@`; that claim was refused (#2116). |
| `#[name]` (Rust) | Brackets add nothing when attributes stack before an item. |
| Free-form attributes | A typo is silent, and two libraries can use one name with different meanings. |
| Attributes as types (Java `@interface`, C# attribute classes, Kotlin `annotation class`) | Types carry data but no behaviour; an attribute carries both, and `-> M` gives its data a named type with methods (section 2). |
| A retention policy (Java's `@Retention`) | Attributes exist only at compile time; run-time reflection is not designed. |
| A metadata type as the attribute, through a derivable `Attribute<K>` (`@Rename(..)`, section 8a's earlier direction) | Two styles of attribute, types and functions; returning the metadata from the function removes the need. |
| Keywords per directive (`inline fun`, `native(..)`) | Each one is a grammar change; the aspect properties RFC-0249 retires show where that leads. |
| `@doc` only, or `///` only | Long text in string arguments is awkward; generated documentation needs `@doc`. |
| Lints in this RFC | Nothing would implement them (section 6a). |
| Module attributes with their own form (Rust's `#![..]`) | A second attribute syntax; a trailing `;` is enough. |

---

## Interactions

- **RFC-0132.** Comptime functions; this RFC makes `@` their invocation form, and adds the `attribute` sugar for them.
- **RFC-0296** (draft). Generated declarations: written names and headers bound to comptime-computed types and
  implementations, Zig's model, in place of attributes that generate items (2026-12-17).
- **RFC-0275.** A named function used as a value has a type of its own (section 3); section 8a's lookup depends on it.
- **RFC-0293.** A function with static parameters is a value of its own type and does not pack into a written function
  type (section 8), which is what lets `display::rename` be passed to `get`. Every parameter of a comptime function is static, and they differ in supply: written ones
  are written, a generic receiver's type parameter is inferred from the receiver, and evidence for its bounds is resolved
  (static, since the whole call runs at compile time).
- **RFC-0092.** `std::meta`'s kinds are what reflection returns; `typeinfo` is invoked as `@typeinfo(..)`.
- **RFC-0249.** Lang items and `@native` are std-only attributes of this form.
- **RFC-0207, RFC-0238, RFC-0094.** Derivations read attributes; generated code may carry them.
- **RFC-0248, RFC-0247.** Default and variadic parameters of attributes; a final `..` uses defaults.
- **RFC-0295** (draft). Option parameters would let an attribute's optional arguments be left out without `..`; open.
- **RFC-0099** (refused 2026-12-15). Attribute paths use `::`, the separator for static members of modules, types and
  aspects: `@display::skip`, `@lang::copy`.
- **Layout and representation (#2515)**, **RFC-0027.** `@repr` and `@extern`.
- **RFC-0212.** `T0045` for std-only attributes.

---

## Open questions

Decided 2026-12-15 (language owner; proposals applied where noted):

1. ~~Attribute declarations.~~ Comptime functions from an item to the same item with metadata appended, declared
   with the `attribute` sugar or directly (section 2; revised 2026-12-16).
2. ~~Inner attributes.~~ At the top of the file, ending with `;` (section 4; proposal).
3. ~~Documentation.~~ `///` comments, read as `@doc` (section 6b).
4. ~~Lint names.~~ Deferred with lints (section 6a).
5. ~~Attributes on expressions.~~ Excluded (proposal).
6. ~~`@cfg`.~~ Excluded; conditional compilation needs its own design (section 7).
7. ~~Name resolution.~~ Ordinary scope (section 5; proposal).

8. ~~The value model.~~ Section 8a: a derivation or a generator (RFC-0296) is a comptime function and reads metadata
   with `f.@get(json::rename)` like any code, as C#'s source generators and Java's processors read typed attribute
   data, not Rust's token parsing (language owner, 2026-12-17).

---

## Decision

**Outcome:** accepted, 2026-12-15 (language owner), as revised before integration: `@f(args)` invokes a comptime
function, and an attribute is a comptime function with an item receiver from `std::meta`. Conditional compilation is
excluded. The value model of library attributes is open for v0.19.0 (open question 8).

Revised 2026-12-16 (language owner): an attribute maps its item to the same item with its metadata appended, declared
with the `attribute` sugar (receiver written as a parameter, no `on` clause) or directly as a comptime function;
computed and named metadata, `@inherited`, and composition; attributes apply in order; generation is RFC-0296.
