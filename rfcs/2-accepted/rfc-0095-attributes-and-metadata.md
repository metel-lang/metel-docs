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

## Summary

Two rules:

1. **`@f(args)` invokes a comptime function** (RFC-0132). The call is evaluated when the program is compiled.
2. **An attribute is a comptime function whose receiver is the item it annotates.** Written before an item, `@f(args)`
   invokes `f` with that item as `self`. The receiver's type, a kind of item from `std::meta`, says where the attribute may
   appear.

```metel
// a library declares its attributes as comptime functions with an item receiver
pub comptime fun skip(self: &meta::Field);
pub comptime fun rename(self: &meta::Field, name: String);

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
- **No new declaration form.** Attributes are comptime functions, declared, imported and resolved like functions. An
  unknown attribute is an unresolved name.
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

### 1. `@f(args)` invokes a comptime function

```text
Attribute      → "@" Path ( "(" Arguments? ")" )?       // before an item, or a module attribute ending with `;`
ComptimeCall   → "@" Path "(" Arguments? ")"             // in an expression
```

- **Two forms, one per function.** An attribute (a comptime function with an item receiver, section 2) is applied only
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
- **Arguments** follow call syntax: positional, then named (RFC-0223). Every parameter of a comptime function is static
  (RFC-0293), so an argument may be a value, a label (`@index(.id)`) or a type (`@size_of(i64)`).
- **Defaults.** A comptime call follows RFC-0248 as any call does: a final `..` uses them (`@width(..)`). An attribute
  application is not a call expression but a form of its own, which desugars to the call of the attribute with the item
  as receiver, the written arguments, and every unwritten parameter at its default: `@deprecated("use x")` is
  `deprecated` with `note = "use x"` and `since` at its default, and `@deprecated("use x", since = Some(value = "0.18"))`
  writes both. A parameter without a default must be written. `..` in an attribute is an error with a fix-it removing
  it, so the form has one spelling. The desugared call cannot be written by hand (section 2). Defaults are evaluated as
  RFC-0248 section 3 rules, and their reads count as in section 8a. *(Language owner, 2026-12-16; this replaces `..` in
  attributes. Option parameters, RFC-0295, stay an open proposal for ordinary functions.)*
- **Parentheses** may be left out only in an attribute with no written argument (`@inline`, `@must_use`). A comptime
  call in an expression always has them (`@pow2(12)`).
- **The first parentheses belong to the call.** A `(…)` directly after `@Path` is always the comptime call's argument
  list: `@factory(x)` passes `x` to `factory`. To call the result, write `@factory()(x)`.
- **A comptime function runs only at compile time, and may be invoked from any code**, ordinary functions included, when
  every argument is known at compile time: `@pow2(12)`, `@size_of(T)` in a generic function (evaluated per
  instantiation). A run-time argument is an error naming the parameter; code wanted at both stages is an ordinary `fun`,
  which compile-time code may call (RFC-0132).
- **Through a local.** `let r := display::rename;` holds a value of `rename`'s own type (section 8a), so `@r("x")` is
  the same application as `@display::rename("x")`. A call through a value of a function's own type is a direct call of the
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

### 2. Attributes are comptime functions with an item receiver

An attribute is a free comptime function (not a method) whose first parameter is `self: &K`, where `K` is a kind of item from `std::meta`, or
a type parameter with any bounds; the attribute is accepted at a position whose kind satisfies them:

```metel
// std::attr
pub comptime fun inline(self: &meta::Fun);
pub comptime fun no_inline(self: &meta::Fun);
pub comptime fun cold(self: &meta::Fun);
pub comptime fun deprecated<I: meta::Named>(self: &I, note: String, since: Option<String> := None);
pub comptime fun doc<I: meta::Any>(self: &I, text: String);
```

- **Written before an item**, `@f(args)` applies `f` with that item as `self`, and the item is the attribute's target. The
  use writes only the other arguments, and unwritten ones take their defaults (section 1): `@deprecated("use x")`.
- **The receiver type is the position check.** `@inline` before a struct is a type error: `&meta::Struct` is not
  `&meta::Fun`. A receiver bounded by aspects accepts every kind that implements them all, and the inferred type
  parameter is determined by the receiver (RFC-0293). The bounds may be `std::meta`'s aspects or a library's own group
  (section 3). An attribute whose bounds no `std::meta` kind satisfies can never be used, and is warned about at its
  declaration. A bound list means every bound (`Item + Member` matches nothing); a union is a named group:

  ```metel
  // std::attr
  aspect MustUseTarget {}
  extend meta::Fun: MustUseTarget;
  extend meta::Struct: MustUseTarget;
  extend meta::Enum: MustUseTarget;
  extend meta::AspectFun: MustUseTarget;
  pub comptime fun must_use<I: MustUseTarget>(self: &I, note: Option<String> := None);
  ```
- **A comptime function without an item receiver is not an attribute.** It can only be invoked in an expression.
  Neither is a comptime method on a `std::meta` kind (`field.@get(..)`, `self.@fields()`): such methods are reflection
  operations, provided by the compiler as `@native` comptime methods.
- **An attribute is invoked only in attribute position,** before its item, which is the receiver. In an expression it may
  be referred to (`field.@get(display::rename)`, section 8a) but not called with a receiver passed explicitly
  (`@display::rename(f, "x")` is an error): metadata is attached only where an item is declared, so reflection does not
  depend on evaluation order and std-only attributes have no second route. Generated items carry attributes by writing
  them out (`emit`, section 8).
- **Without a body.** A comptime function may have no body only if it has an item receiver and declares no result (its
  result is then the record of its non-receiver parameters, section 8a), or is host-provided (`@native`, RFC-0249),
  when the host computes the declared result. A bodyless function that declares a result and is not `@native`
  (`comptime fun label(self: &meta::Field, n: i64) -> String;`) is an error suggesting either removing the result or
  writing a body (adversarial review, 2026-12-16). The compiler's attributes (section 6) are bodyless and declare no
  result; their spec row gives what the compiler does with the record.
- **What a library attribute records, and how it is read, is open** (section 8). This RFC fixes how an attribute is
  declared, where it may be written and how it is invoked; the value model is decided with comptime evaluation in
  v0.19.0.
- **Repetition.** An attribute may be used once per item unless its declaration is marked `@repeatable`, itself an
  attribute in `std::attr` whose receiver is a comptime function's declaration.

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

The types are static by sort (RFC-0293): they exist only at compile time. This RFC needs only their names and the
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
- **Attribute or expression: decided for the whole stack.** In a block, a run of `@path(args)`, each taking its greedy
  argument list, is attributes when what follows starts a declaration under the declaration grammar: its FIRST set,
  modifiers included (`pub`, `comptime`, class keywords such as `copy` and `linear`, aspect properties such as
  `declared`), not a list kept here. Otherwise the first `@` begins an expression. A contextual word that could also be
  an identifier is unambiguous, since an expression is never directly followed by an identifier without `;`; so
  `@doc("point") copy struct Point { x: i64 }` in a block is an attribute on `Point` (adversarial review, 2026-12-16). So `@inline @doc("inner") fun inner() { .. }` in a
  block is two attributes on `inner`. Two expressions cannot follow each other without `;`, so no statement is lost.
  Attributes are not written on expressions or expression statements. A parameter list has no expression statements, so
  attributes on parameters are never ambiguous.
- **A module attribute ends with `;`** because it annotates no following item; the `;` tells it apart from an attribute on
  the first declaration.
- **The header takes precedence.** A module may contain statements, so `@path(args);` at the top of a file could also
  be an expression statement. Every `@path(args);` before the first import or declaration is a module attribute. A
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
| `@std_only` | `ComptimeFun` | The attribute may be used only in std (`T0045` elsewhere) | this RFC |
| `@allow`, `@warn`, `@deny` | | Reserved; lints are deferred (section 6a) | a lint RFC |
| `@repr(..)` | `Struct`, `Enum` | Representation | Layout and representation (#2515) |
| `@lang::copy`, `@lang::option`, .. | per key | The compiler knows the item as that lang item | RFC-0249 |
| `@native` | `Fun`, `Type`, `ComptimeFun` | The host provides the item | RFC-0249 |
| `@extern(abi)` | `Fun` | Foreign function interface | Interop (RFC-0027, v0.20.0) |
| `@test` | `Fun` | A test function | reserved |

Attributes only std may use (the lang items, `@native`) are marked `@std_only`; using one outside std is `T0045`, as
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

#### 8a. Leading direction: an attribute returns its metadata

Recorded 2026-12-15 by the language owner. An earlier direction the same day, in which an attribute attached metadata of
a declared type and returned the item, with a derivable `Attribute` aspect making the metadata type itself the attribute
(`@Rename(..)`), was set aside: it gave attributes two styles, types for data and functions for behaviour.

**An attribute's return value is its metadata, and metadata is looked up by the attribute function.** Every attribute
stays a comptime function, in one style:

```metel
// No body: the result, and so the metadata, is the record of the non-receiver parameters
pub comptime fun rename(self: &meta::Field, name: String);
//   signature: (self: &meta::Field, name: String) -> .{ .name: String }
//   @display::rename("Full Name") attaches .{ .name = "Full Name" }

// A body computes the metadata; the return type is its type
pub comptime fun rename(self: &meta::Field, name: String) -> .{ .name: String } {
    .{ .name = name.to_lowercase() }
}

// A check: returns (); the attribute's presence is still recorded
pub comptime fun must_use(self: &meta::Fun) {
    if self.@return_type() == () { @compile_error("`@must_use` on a function that returns ()"); }
}
```

- **A bodyless comptime function returns the record of its non-receiver parameters,** when it declares no result. This is
  its signature, not a rule of lookup: `@std_only pub comptime fun copy(self: &meta::Aspect);` returns `.{}`. A
  `@native` comptime function declares its result (RFC-0249), so the rule does not apply to it. A bodyless function
  that is neither may not declare a result (section 2).

**The function is the key: `display::rename` is a reference to that function.** A comptime function is invoked only
with `@` (section 1), so the bare name is not a call. Used as a value it has a type of its own, unique to the
declaration, with no fields (RFC-0275 section 3); it does not pack into a written function type, because its parameters
are static (RFC-0293 section 8). Reflection takes it as an ordinary generic argument, bounded by an aspect the compiler
provides:

```metel
// std::meta
// Provided by the compiler for the own type of every comptime function whose receiver accepts K. No user impls.
pub aspect AnyAttribute<K> {
    type Meta;                   // the function's result type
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
fun_decl.@has(must_use)                      // boolean

fun_decl.@get(display::rename)               // error: rename's type implements Attribute<meta::Field>, not Attribute<meta::Fun>
field.@get(|f, n| @display::rename(n))       // error: a closure's type does not implement Attribute
field.@get(len)                              // error: `len` is not a comptime function

comptime fun collect<A: meta::Attribute<meta::Field>>(s: &meta::Struct, a: A) -> List<A::Meta> {
    s.@fields().filter_map(|f| f.@get(a))      // the function, passed along by reference
}
```

- **Cardinality is in the type.** `field.@get(tag)` on a `@repeatable` `tag` is a type error ("`tag` is repeatable; use
  `get_all`"); `get_all` returns every use in source order. The order between different attributes does not matter
  (section 4); repeated uses of one attribute keep the order they were written in.
- **Attributes may read each other, on demand.** Each use's metadata is evaluated the first time a value read needs it
  (RFC-0294's on-demand tasks). What exists once the item is registered (its name, kind, declared types, fields and the
  list of its attribute uses) is read without evaluating anything, so `self.@has(b)`, like `self.@fields()`, forces
  nothing. `get` and `get_all` force the values of the uses they read, per use; those are the only edges, whether the
  read is in the body or in a default selected for an omitted argument. A cycle of forced values (`@a` gets `b`, `@b`
  gets `a`) is an evaluation cycle, reported with its chain (RFC-0294 section 3); `@a` and `@b` each asking `has` of the
  other is not. `get_all` returns its values in source order, whatever order they were evaluated in. *(Adversarial
  review, 2026-12-16.)*
- **The metadata type is fixed by the declaration.** An attribute's result type, declared or synthesized from its
  parameters, may not mention any of the attribute's type parameters: neither a generic receiver's (`I` in
  `deprecated<I: Named>`) nor any other (`T` in `tag<T>(self: &meta::Field, value: T)`, whose uses `@tag(1)` and
  `@tag("one")` would give two metadata types for one `Attribute<K>::Meta`, RFC-0228). It is an error at the
  declaration. A type parameter that does not reach the result stays allowed, for a check in the body. *(Adversarial
  review, 2026-12-16; this closes the former open question on generic receivers.)*
- **Identity is in the type.** Two attributes with one signature have different types; a closure or another function is
  never confused with the attribute. A generic receiver (`deprecated<I: Item>`) gives `Attribute<K>` for every `K` its
  bound accepts.
- **No new sort and no expected-type reading.** `display::rename` means that function everywhere; `get` is an ordinary
  generic function. Treating the name as an RFC-0232 function value would lose identity (a named function used as a
  value has the erased written type, RFC-0232 rule 4) and be forbidden for static parameters (RFC-0293 section 8 before
  2026-12-16); both were changed for this, as recorded in those RFCs (adversarial review, 2026-12-16).
- **No ceremony.** When the metadata is the arguments, the attribute has no body. A body is written only to check the
  item or compute the value.
- **Nominal metadata is optional.** An attribute that wants a named metadata type returns a struct (`-> RenameInfo`).
  Two attributes returning one type do not conflict, since the key is the function.
- **Only metadata changes, by construction.** An attribute does not return the item, so it cannot replace it.
- **The compiler's attributes are read the same way:** `item.@get(deprecated)` is `Option<.{ .note: String, .since: Option<String> }>`.

Questions for that review:

1. **Composite attributes.** An attribute that implies others (one option setting several) cannot attach them under this
   model. Either a later metadata-only `self.@also(@other(..))`, or not supported.

### 9. What attributes cannot do

- **Generate code.** Code generation is comptime's (`emit`) or a derivation's. `@derive` does not exist.
- **Change types or ownership**, except where their spec row says so (`@repr`, the lang items, `@native`). A hint
  can be removed without changing what a program does.
- **Act as macros.** An attribute cannot replace its item or add to it; at most it attaches metadata (section 8a).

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
| An `attribute` declaration with an `on` clause (this RFC until 2026-12-15) | A second kind of compile-time function; `on` duplicates what a receiver type expresses, and a later attribute body would need the item handed over separately. |
| `@fun` as a separate declaration form for comptime functions and attributes | Replaces `comptime fun` and is part of a larger `@` family; deferred to RFC-0132 (Future directions). |
| A separate namespace for comptime functions | No collisions between `@test` and a user's `test`, but a second kind of name lookup; collisions are rare and the error is clear. |
| `#name` (this RFC from 2026-08-23 to 2026-12-15) | Chosen only because the allocator RFCs had claimed `@`; that claim was refused (#2116). |
| `#[name]` (Rust) | Brackets add nothing when attributes stack before an item. |
| Free-form attributes | A typo is silent, and two libraries can use one name with different meanings. |
| Attributes as types (Java `@interface`, C# attribute classes, Kotlin `annotation class`) | Types carry data but no behaviour; a comptime function carries both, and its return type is the data (section 8a). |
| A metadata type as the attribute, through a derivable `Attribute<K>` (`@Rename(..)`, section 8a's earlier direction) | Two styles of attribute, types and functions; returning the metadata from the function removes the need. |
| Keywords per directive (`inline fun`, `native(..)`) | Each one is a grammar change; the aspect properties RFC-0249 retires show where that leads. |
| `@doc` only, or `///` only | Long text in string arguments is awkward; generated documentation needs `@doc`. |
| Lints in this RFC | Nothing would implement them (section 6a). |
| Module attributes with their own form (Rust's `#![..]`) | A second attribute syntax; a trailing `;` is enough. |

---

## Interactions

- **RFC-0132.** Comptime functions; this RFC makes `@` their invocation form, and allows a body to be absent for
  attributes and host-provided functions.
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

1. ~~Attribute declarations.~~ Comptime functions with an item receiver (section 2), replacing the `attribute`
   declaration decided earlier the same day.
2. ~~Inner attributes.~~ At the top of the file, ending with `;` (section 4; proposal).
3. ~~Documentation.~~ `///` comments, read as `@doc` (section 6b).
4. ~~Lint names.~~ Deferred with lints (section 6a).
5. ~~Attributes on expressions.~~ Excluded (proposal).
6. ~~`@cfg`.~~ Excluded; conditional compilation needs its own design (section 7).
7. ~~Name resolution.~~ Ordinary scope (section 5; proposal).

Open, for v0.19.0:

8. **The value model** (section 8): what a library attribute records and how it is read. Leading direction: an attribute
   returns its metadata, looked up by the attribute function (section 8a).

---

## Decision

**Outcome:** accepted, 2026-12-15 (language owner), as revised before integration: `@f(args)` invokes a comptime
function, and an attribute is a comptime function with an item receiver from `std::meta`. Conditional compilation is
excluded. The value model of library attributes is open for v0.19.0 (open question 8).
