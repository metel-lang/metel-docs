---
id: rfc-0095
title: "Attributes and the Compiler's Attributes"
date: '2026-07-09'
coverage:
  "1": { spec: "spec.attributes.the-attribute-form.legality-1" }
  "2": { spec: "spec.attributes.attribute-declarations.legality-1" }
  "3": { spec: "spec.attributes.kinds-of-item.legality-1" }
  "4": { spec: "spec.attributes.where-attributes-are-written.legality-1" }
  "5": { spec: "spec.attributes.attribute-names.legality-2" }
  "6": { spec: "spec.attributes.the-attribute-table.legality-1" }
  "7": { kind: untestable, reason: "Conditional compilation is excluded; the section states no rule." }
  "8": { spec: "spec.attributes.attribute-arguments.legality-1" }
  "9": { kind: untestable, reason: "A statement of what attributes are not (code generation, macros); the positive rules are sections 1 to 6." }
status: integrated
updated: '2026-12-22'
tracking: 'https://github.com/metel-lang/metel-core/issues/934'
bucket: extended
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2566'
impl_status: not-started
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

> **Split (language owner, 2026-12-17).** This RFC kept the part integrated in v0.18.0: the attribute form, its
> resolution, `std::meta`'s kinds of item, and the compiler's attributes, declared without a body in `std::lang`
> (section 2). Comptime calls with `@` in expressions, comptime methods, library attributes (the `attribute` form with a
> body or metadata, attributes written as comptime functions, `@with`, `@apply`, composition, `@inherited`) and the
> metadata model (`get`, `get_all`, `has`, the former section 8a) moved to RFC-0298, under review for v0.19.0 with
> RFC-0132, on which they depend. PROCESS.md's split rule: the two halves are closed by different things, a decision
> now and a dated dependency. The text of RFC-0298 is the design this RFC recorded on 2026-12-16 and 2026-12-17.

> **Status — integrated (2026-12-17).** spec text landed in reference/spec (stage Lang items and metadata); implementation tracked by metel-core#2566

## Summary

An attribute is written `@name` or `@name(args)` before an item. It is resolved like a function name, and its receiver,
a kind of item from `std::meta`, says where it may appear. This RFC defines the form, how it is resolved, and the
compiler's attributes: hints, deprecation, documentation, representation, std's lang items (RFC-0249) and native
bindings. Library attributes, with metadata that derivations read, are RFC-0298's.

```metel
/// Returns the origin.
@deprecated("use `Point::origin()`")
pub fun zero() -> Point { Point(x = 0, y = 0) }

@inline fun area(p: &Point) -> i64 { p.x * p.y }

@lang::copy
pub declared derivable aspect Copy requires derived Clone, !Deinit { }
```

- **One syntax** for compiler hints, deprecation, representation, std's lang items and native bindings, replacing
  keywords (`native(@..)`) and aspect properties matched by spelling (RFC-0249).
- **Positions are types.** An attribute used where its receiver type does not fit is a type error.
- **Attributes do not change what a program means**, except the compiler's own whose spec rows say they do (`@repr`,
  the lang items, `@native`).
- **Library attributes come later on the same form** (RFC-0298): an attribute is a comptime function whose receiver is
  the item, and the compiler's attributes are its bodyless case.

---

## Motivation

Directives accumulate as keywords (`native(@..)`, the aspect properties `declared`, `derivable`, `implicit`), as magic
names that the compiler matches by spelling (RFC-0249 motivation 2), or as comments. Each new one is a grammar change and an
exception.

Derivations need metadata. A `derives Display` that should skip a field, or a serializer that should rename one, needs
per-field configuration next to the field. Rust's derive macros read sibling attributes (`#[serde(rename = "..")]`); Java,
C# and Kotlin read annotations by reflection. Metel's derivations (RFC-0207, RFC-0238) will read them through comptime
reflection.

This RFC gives the compiler's directives one form now. Library attributes, which need comptime evaluation (RFC-0132),
use the same form when RFC-0298 lands: an attribute is then a comptime function whose receiver is the item it
annotates, and the declarations of section 2 are its bodyless case.

---

## Proposal

### 1. The attribute form

```text
Attribute → "@" Path Turbofish? ( "(" Arguments? ")" )?   // before an item, or a module attribute ending with `;`
```

- **Arguments** follow call syntax: positional, then named (RFC-0223). Each is a constant expression (section 8),
  checked against the declared parameter's type. A plain path is the only type argument (`@repr(..)` takes none yet);
  label arguments wait for RFC-0175.
- **Defaults.** An attribute application is a form of its own, not a call expression: every unwritten parameter takes
  its default. `@deprecated("use x")` is `deprecated` with `note = "use x"` and `since` at its default, and
  `@deprecated("use x", since = Some(value = "0.18"))` writes both. A parameter without a default must be written.
  `..` in an attribute is an error with a fix-it removing it, so the form has one spelling. *(Language owner,
  2026-12-16. Option parameters, RFC-0295, stay an open proposal for ordinary functions.)* Rest parameters (RFC-0247)
  are not declared by any compiler attribute; RFC-0298 gives their rule.
- **Parentheses** may be left out when no argument is written (`@inline`, `@must_use`).
- **An attribute is applied by name.** The path must resolve, by name resolution alone, to an attribute declaration:
  through imports, `import .. as` and re-exports, never through a `let` or a parameter. Which attributes an item
  carries is then known once names are resolved, before anything is evaluated. This is the rule of Java, C#, Kotlin,
  Swift and Rust. *(Adversarial review, 2026-12-17.)*
- **`@` has no other meaning in v0.18.0.** After `native(@..)` becomes `@native` (RFC-0249), `@` appears only in this
  form; the grammar's `NativeBinding` rule is removed. `@f(args)` in an expression and `value.@name(args)` are reserved
  for RFC-0298: using one is an error, "comptime calls are not yet supported".

### 2. The compiler's attributes are declared without a body

*(v0.18.0 review, language owner, 2026-12-17: the declaration form `std::lang` needs is defined here, so it does not
depend on RFC-0298's comptime functions.)*

```metel
// std::lang, the compiler's table (RFC-0249 section 1); std::attr re-exports those user code writes
pub attribute inline(self: meta::Fun);
pub attribute no_inline(self: meta::Fun);
pub attribute cold(self: meta::Fun);
pub attribute deprecated<I: meta::Named>(self: I, note: String, since: Option<String> := None);
pub attribute must_use<I: MustUseTarget>(self: I, note: Option<String> := None);
pub attribute doc<I: meta::Any>(self: I, text: String);
@std_only pub attribute copy(self: meta::Aspect);           // a lang key (RFC-0249)
```

- **The form.** `attribute name(self: K, params);` declares an attribute with no body. `K` is a kind of item from
  `std::meta` (section 3), or a type parameter bounded by `std::meta`'s aspects or a group declared beside it, inferred
  from the item. The other parameters have types and may have defaults, which are constant expressions (section 8).
- **Only in `std::lang`.** In v0.18.0 the compiler's attributes are the only attributes: a closed registry, identified
  by name in `std::lang` (RFC-0249 section 1), each with a row in section 6 or in RFC-0249's key table saying what the
  compiler does with it. An `attribute` declaration anywhere else is an error, "library attributes are not yet
  supported" (RFC-0298). A declaration in `std::lang` with no row is an error when std is loaded.
- **The receiver type is the position check.** `@inline` before a struct is a type error: `meta::Struct` is not
  `meta::Fun`. A bound list means every bound; a union is a named group:

  ```metel
  // std::lang
  aspect MustUseTarget {}
  extend meta::Fun: MustUseTarget;
  extend meta::Struct: MustUseTarget;
  extend meta::Enum: MustUseTarget;
  extend meta::AspectFun: MustUseTarget;
  ```
- **Checks at the use, immediately.** When names are resolved and the arguments checked, the compiler checks the
  receiver, the arguments against the parameter types, cardinality (a second use of an attribute not marked
  `@repeatable` on one item is an error naming both, with a code of its own, RFC-0249 section 6b) and provenance (`@std_only`, section 6). It reads the validated
  arguments directly: `@deprecated`'s warning text is its `note`. No compiler attribute runs code.
- **Applied directly.** A compiler attribute is applied only by writing it before its item; RFC-0298's composition and
  `@apply` may not apply one. Whether an item carries a compiler attribute is therefore known when names are resolved,
  and a compiler attribute's arguments are evaluated in the query that uses them (RFC-0294 section 2), whatever their
  position among the item's attributes, as rustc reads `#[repr]` directly. *(Adversarial reviews, 2026-12-17.)*
- **Attributes on these declarations.** `@std_only` and `@repeatable` are written on an `attribute` declaration; its
  kind is `meta::ComptimeFun`, since RFC-0298 makes every attribute a comptime function and these are its bodyless case.

### 3. `std::meta`: the kinds of item

`std::meta` exports one compile-time-only type per kind of item, and aspects for the usual groups. They are declared in
`std::lang`, since the compiler checks receivers against them, and re-exported here (RFC-0249 section 6):

| Type | The item | Type | The item |
|---|---|---|---|
| `Module` | a module (section 4) | `Extend` | an `extend` block |
| `Import` | an `import` | `Field` | a struct or record field, or a variant's field |
| `Fun` | a function, or a method in an `extend` block: one concrete function | `Variant` | an enum variant |
| `Struct`, `Record`, `Enum` | a type declaration | `Param` | a function parameter |
| `Aspect` | an aspect | `Let` | a `let` or `var` statement |
| `Type` | a type alias, an opaque type, or an associated type's definition in an `extend` | `ComptimeFun` | a comptime function, and an `attribute` declaration (section 2), for attributes on attributes |
| `AspectFun` | a method declared in an aspect: a requirement, or a default body generic over `Self` | `AspectType` | an associated type declared in an aspect |
| `Const` | a module-level `let`, a declaration (RFC-0297) | | |

| Aspect | Implemented by |
|---|---|
| `Item` | `Fun`, `Struct`, `Record`, `Enum`, `Aspect`, `Type`, `Const`, `Extend`, `Import`, `ComptimeFun` |
| `Member` | `Field`, `Variant`, `AspectFun`, `AspectType` |
| `Named` | the kinds other code refers to by name: `Module`, `Fun`, `Struct`, `Record`, `Enum`, `Aspect`, `Type`, `Const`, `ComptimeFun`, `Field`, `Variant`, `AspectFun`, `AspectType` |
| `Any` | every kind |

`std::meta` also declares `TypeParam`, which is not a kind of item: it is the type of an attribute parameter that names
a type parameter of the annotated item (section 8).

The types exist only at compile time. This RFC needs only their names and the aspects, as receivers. **In v0.18.0 the kinds and their aspects may be written only in an attribute declaration's receiver,
in the bounds of the type parameter that supplies the receiver (`doc<I: meta::Any>(self: I, ..)`; Eleventh stage review, 2026-12-17.),
in the `extend` lines that define a group** (`extend meta::Fun: MustUseTarget;`), and, for `TypeParam`, as the type of
an attribute declaration's parameter; any other position, such as
`let x: [meta::Const; 0] := [];`, is an error. RFC-0132's static-only rule (section 1.1, rule 7) replaces this
restriction with the general one, and no v0.18.0 program changes meaning. *(Sixth stage review, language owner, 2026-12-17.)* Values of them,
and their methods (`self.@return_type()`, `self.@fields()`), are the reflection API that RFC-0092 and RFC-0298 define,
so reflection and attributes share one model of an item.

### 4. Where attributes are written

| Position | Receiver | Example |
|---|---|---|
| Item declarations | `Fun`, `Struct`, `Record`, `Enum`, `Aspect`, `Type`, `Extend`, `Import`, `ComptimeFun` | `@inline fun f() { .. }` |
| Items inside `extend` blocks | `Fun`, `Type` | `@native fun to_string(&self) -> String;` |
| Items inside `aspect` blocks | `AspectFun`, `AspectType` | `@doc("the element type") type Item;` |
| Fields and variants | `Field`, `Variant` | `@deprecated("use name") full_name: String` |
| Parameters (below) | `Param` | `fun run(@doc("print every step") verbose: boolean)` |
| Module-level `let` | `Const` | `@deprecated("use WIDTH") pub let OLD_WIDTH: u64 := 4;` |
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
  `@repeatable` attribute keep their source order.
- **No brackets.** `@inline`, not `@[inline]`.
- **Attribute or expression: decided for the whole stack.** In a block, a run of attributes, each scanned with the full
  `Attribute` production (its greedy argument list, or none), is attributes when what follows begins an attribute
  target: the FIRST set of `AttributeTarget`, the nonterminal for what may carry attributes (item declarations with
  their modifiers, such as `pub`, `comptime`, class keywords like `copy` and `linear`, aspect properties like
  `declared`; `let` and `var` statements; and fields, variants and parameters in their own lists), not a list kept
  here. Expression statements are not targets, so once RFC-0298 adds comptime calls, `@width() - 1;` and
  `@factory()(x);` are expressions. Otherwise the first `@` begins an expression, which is reserved in v0.18.0. This is how C# decides
  between an attribute list and a collection expression (adversarial review, 2026-12-17; the FIRST set of
  `Declaration`, which includes expression statements, was used before). A contextual word that could also be
  an identifier is unambiguous, since an expression is never directly followed by an identifier without `;`; so
  `@doc("point") copy struct Point { x: i64 }` in a block is an attribute on `Point` (adversarial review, 2026-12-16). So `@inline @doc("inner") fun inner() { .. }` in a
  block is two attributes on `inner`. Two expressions cannot follow each other without `;`, so no statement is lost.
  Attributes are not written on expressions or expression statements. A parameter list has no expression statements, so
  attributes on parameters are never ambiguous.
- **A module attribute ends with `;`** because it annotates no following item; the `;` tells it apart from an attribute on
  the first declaration.
- **The header.** Every attribute ending with `;` before the first import or declaration is a module attribute. No
  module has statements (RFC-0297), so nothing else can be written there. *(Adversarial review, 2026-12-16; simplified
  2026-12-17.)*

### 5. Names

- **Ordinary resolution.** `@name` resolves `name` as a path in scope, like a function name. `std::attr`'s names are in the prelude: `std::prelude` exports them with `std::core`'s (RFC-0294 section 2, step 3).
  A library's attributes are imported with `import`, and `@display::skip` is `skip` from the module that `display` names.
- **Unknown names** are `T0003`. A name that resolves to something other than an attribute declaration is an error that
  says so.
- **Attribute declarations are found only after `@`.** They form their own namespace category, as Rust keeps
  attribute macros in its macro namespace: `@inline` looks up attributes, through the same tiers, and an ordinary
  expression, type or pattern never finds one, so `enum Directive { inline }` with `let d: Directive := inline;` keeps
  meaning the variant. RFC-0298 adds positions that expect an attribute, such as the key of `get`, `get_all` and `has`
  (`field.@get(display::rename)`); there lookup is in the attribute category, as Rust resolves a path in its macro
  namespace by position. Everywhere else the rule stands. The converse is the next rule: after `@`, every declaration is a candidate, so a misspelt or shadowed attribute
  is reported rather than skipped. *(Ninth stage review, 2026-12-17.)*
- **Shadowing.** A local declaration named like a prelude attribute shadows it; `@inline` then names the local declaration
  and, if that is not an attribute declaration, is an error. The error names the local and the attribute's full path, which
  still works: `@std::attr::inline`.
- **Checks follow the resolved declaration, not the name.** Rules attached to a std attribute (`T0045` for std-only
  attributes, the meaning of a compiler attribute) apply to an invocation whose name resolves to that declaration,
  however it is spelled: `import std::attr::native as host;` then `@host` is `@native`, and is `T0045` outside std. A
  library's own attribute named `native` is unrelated to `std::attr::native`.
- **`///` resolves by identity.** A documentation comment is an application of the compiler's `doc` attribute, the
  declaration in `std::lang`, so no `doc` in scope and no move of `std::attr`'s re-export changes it (section 6b). *(Adversarial review, 2026-12-16.)*

### 6. The compiler's attributes

| Attribute | Receiver | Meaning | Owner |
|---|---|---|---|
| `@inline`, `@no_inline`, `@cold` | `Fun` | A hint; never changes behaviour. `@inline` and `@no_inline` on one function is an error | this RFC |
| `@must_use`, `@must_use(note = Some(..))` | `Fun`, `AspectFun`, `Struct`, `Enum` (a group in `std::lang`, section 2) | Warns when a result is discarded | this RFC |
| `@deprecated(note)`, `@deprecated(note, since = Some(..))` | `Named` | Warns at each use outside the declaring module | this RFC |
| `@doc(text)` | `Any` | Documentation; `///` comments are read as it (section 6b) | this RFC |
| `@repeatable` | `ComptimeFun` | The attribute may be used more than once per item | this RFC |
| `@inherited` | `Any` | Reserved; library attributes (RFC-0298) | RFC-0298 |
| `@std_only` | `ComptimeFun` | The attribute may be used only in std (`T0045` elsewhere) | this RFC |
| `@allow`, `@warn`, `@deny` | `Any` | Reserved; lints are deferred (section 6a) | a lint RFC |
| `@repr` | `Any` | Reserved until Layout and representation (#2515) defines it | #2515 |
| `@lang::copy`, `@lang::some`, .. | per key | The compiler knows the item as that lang item | RFC-0249 |
| `@native` | `Fun`, `Type` (`ComptimeFun` with RFC-0298) | The host provides the item | RFC-0249 |
| `@extern` | `Any` | Reserved until Interop (RFC-0027, v0.20.0) defines it | RFC-0027 |
| `@test` | `Any` | Reserved for test functions | a testing RFC |

**Active and reserved entries in v0.18.0.** Active: `@inline`, `@no_inline`, `@cold`, `@must_use`, `@deprecated`,
`@doc`, `@repeatable`, `@std_only`, the lang keys and `@native`. Reserved: `@inherited`, `@allow`, `@warn`, `@deny`,
`@repr`, `@extern` and `@test`, each declared in `std::lang` with the receiver `meta::Any` and no parameters
(`pub attribute repr<I: meta::Any>(self: I);`), so the name cannot be taken, and given its parameters by the RFC that
activates it. **A use of a reserved entry is an error**, "`@repr` is reserved", reported as soon as the attribute's path
resolves to it, before the names in its arguments and turbofish are resolved (RFC-0294 section 2, step 3) and before
its receiver, arity or arguments are checked; rustc's reserved attribute names work the same way.
*(Fourth and fifth stage reviews, 2026-12-17.)* Every `attribute` declaration's kind is `ComptimeFun` (section 2), the receiver of `@repeatable` and
`@std_only`.

The compiler's attributes are declared in `std::lang`, the compiler's table, and identified there by name (RFC-0249
section 1); `std::attr`, whose names `std::prelude` exports, re-exports those user code writes. Attributes only std may use (the lang items,
`@native`) are marked `@std_only`; using one outside std is `T0045`, as
RFC-0212 section 3 rules for std-only features today. `@std_only` is itself std-only by this rule, not by marking its
own declaration, which is plain; a user attribute marked `@std_only` is `T0045`.

**Which declarations a call consults.** `@deprecated` and `@must_use` apply to every call that resolves to the
declaration carrying them. A call to an aspect method resolves to the aspect's slot (its declaration of the method)
whatever its form: method syntax, aspect-qualified (RFC-0259), through a bound or through `dyn`. When the impl is known
where the call is checked (a concrete receiver type, as in `s.m()` or `s.A::m()`), the call also resolves to the impl's
method (RFC-0228), and that method's attributes apply too; through a bound or `dyn` only the slot's do, and nothing is
reported per instantiation. Each annotated declaration gives its own `@deprecated` warning; `@must_use` applies if either
carries it, and a discarded result warns once. *(Adversarial review, 2026-12-16.)* **On a type, `@must_use` reads the
result's type, not the callee**: an expression statement whose value has a `@must_use` type warns, whatever produced it
(`check();` returning a `@must_use struct Status`), as Rust's `#[must_use]` on a type does; `let _ := check();` is an
explicit discard and does not warn, for either form. *(Twelfth stage review, 2026-12-17.)*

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
an application of the compiler's `doc` attribute with that text, by identity (section 5), as if written
`@std::attr::doc("..")`, so it attaches wherever `@doc` may be written, a parameter included. A `///` comment with no
such target after it (`1 + /// note` before `2`) is an error,
as Rust's E0585 is, so documentation is never dropped silently. *(Tenth stage review, 2026-12-17.)* `@doc` stays available for documentation that generated code carries; both on one
item is an error. Ordinary `//` comments are unchanged.

### 7. Conditional compilation is excluded

Conditional compilation is not part of this RFC (language owner, 2026-12-15). It needs its own design: it runs before
names are resolved, so it cannot be an ordinary comptime function, and a compile-time `if` at item level (Future
directions) may serve instead of an attribute. `cfg` is not reserved.

### 8. Arguments are constant expressions

- **Constant expressions.** An attribute's arguments, and its parameters' defaults, are constant expressions as RFC-0297
  defines them for module-level constants, with the same typing; RFC-0298 widens both to comptime expressions.
- **Arguments do not mention a generic parameter in scope at the annotated item.** An attribute applies once per
  declaration, so neither its arguments nor the defaults they select may depend on an uninstantiated generic parameter:
  the item's own, an enclosing declaration's (function, struct, enum, extend block, aspect), or a generic `Self`. Each is
  an error naming the binder:

  ```metel
  @repr(align = SIZE_OF_T) struct S<T> { .. }      // once #2515 activates `@repr`: fine only if SIZE_OF_T is a module constant
  ```

  *(Adversarial review, 2026-12-16.)*
- **A type parameter is named, not evaluated.** A parameter of type `meta::TypeParam` takes the name of a type parameter
  of the annotated item or of an enclosing declaration, and denotes that binder; the argument is resolved in the item's
  generic scope and never evaluated, so the rule above does not apply to it. Any other argument for such a parameter is
  an error, as is a default for one or a receiver of that type; an argument is always written. No attribute of
  v0.18.0 takes one; the rule is for attributes about a binder, such as the unsafe drop promise RFC-0122 section 2
  leaves to a later RFC:

  ```metel
  attribute a(self: meta::Fun, param: meta::TypeParam);
  extend<T> List<T> { @a(T) fun f(&self) { .. } }      // names `T`, the extend block's binder
  ```

  A general rule rather than an exception for one attribute: any attribute that is about a binder names it this way,
  and the binder's identity is fixed by the declaration, so the attribute still applies once per declaration.

### 9. What attributes cannot do

- **Generate code.** Code generation is comptime's (`emit`) or a derivation's, and RFC-0296 proposes declarations
  whose types or implementations a comptime function computes. `@derive` does not exist.
- **Change types or ownership**, except where their spec row says so (`@repr`, the lang items, `@native`). A hint
  can be removed without changing what a program does.
- **Act as macros.** An attribute cannot replace its item or add items. Generated items are named by written
  declarations (RFC-0296).

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| An `attribute` declaration with an `on` clause (this RFC until 2026-12-15) | `on` duplicates what a receiver type expresses. The `attribute` keyword returned on 2026-12-16 as a sugar for a comptime function, with the receiver written as a parameter. |
| A separate namespace for comptime functions | No collisions between `@test` and a user's `test`, but a second kind of name lookup; collisions are rare and the error is clear. |
| `#name` (this RFC from 2026-08-23 to 2026-12-15) | Chosen only because the allocator RFCs had claimed `@`; that claim was refused (#2116). |
| `#[name]` (Rust) | Brackets add nothing when attributes stack before an item. |
| Free-form attributes | A typo is silent, and two libraries can use one name with different meanings. |
| A retention policy (Java's `@Retention`) | Attributes exist only at compile time; run-time reflection is not designed. |
| Keywords per directive (`inline fun`, `native(..)`) | Each one is a grammar change; the aspect properties RFC-0249 retires show where that leads. |
| `@doc` only, or `///` only | Long text in string arguments is awkward; generated documentation needs `@doc`. |
| Lints in this RFC | Nothing would implement them (section 6a). |
| Module attributes with their own form (Rust's `#![..]`) | A second attribute syntax; a trailing `;` is enough. |

---

## Interactions

- **RFC-0298.** Library attributes, comptime calls with `@`, and the metadata model, split from this RFC on 2026-12-17;
  the compiler's attributes of section 2 are their bodyless case.
- **RFC-0249.** Lang items and `@native` are std-only attributes of this form, declared in `std::lang`.
- **RFC-0294, RFC-0297.** Attributes are resolved with names; arguments are constant expressions (RFC-0297).
- **RFC-0132.** Comptime evaluation, which RFC-0298 needs.
- **RFC-0248.** Default parameters; in an attribute they are implied, with no `..`.
- **RFC-0295** (draft). Option parameters for ordinary functions; open.
- **RFC-0099** (refused 2026-12-15). Attribute paths use `::`: `@display::skip`, `@lang::copy`.
- **Layout and representation (#2515)**, **RFC-0027.** `@repr` and `@extern`.
- **RFC-0212.** `T0045` for std-only attributes.

---

## Open questions

Decided 2026-12-15 (language owner; proposals applied where noted):

1. ~~Attribute declarations.~~ The compiler's: bodyless `attribute` declarations in `std::lang` (section 2). Library
   attributes: RFC-0298.
2. ~~Inner attributes.~~ At the top of the file, ending with `;` (section 4; proposal).
3. ~~Documentation.~~ `///` comments, read as `@doc` (section 6b).
4. ~~Lint names.~~ Deferred with lints (section 6a).
5. ~~Attributes on expressions.~~ Excluded (proposal).
6. ~~`@cfg`.~~ Excluded; conditional compilation needs its own design (section 7).
7. ~~Name resolution.~~ Ordinary scope (section 5; proposal).

8. ~~The value model.~~ Moved to RFC-0298 with the metadata model (2026-12-17).

---

## Decision

**Outcome:** accepted, 2026-12-15 (language owner), as revised before integration: `@f(args)` invokes a comptime
function, and an attribute is a comptime function with an item receiver from `std::meta`. Conditional compilation is
excluded. The value model of library attributes is open for v0.19.0 (open question 8).

Revised 2026-12-16 (language owner): an attribute maps its item to the same item with its metadata appended, declared
with the `attribute` sugar (receiver written as a parameter, no `on` clause) or directly as a comptime function;
computed and named metadata, `@inherited`, and composition; attributes apply in order; generation is RFC-0296.

Split 2026-12-17 (language owner): this RFC is the v0.18.0 half, the attribute form and the compiler's attributes;
library attributes, comptime calls and the metadata model are RFC-0298.

Amended 2026-12-22 (language owner, review of metel-docs#941): an attribute parameter of type `meta::TypeParam` names
a type parameter of the annotated item or of an enclosing declaration and is not evaluated (section 8). It was added for RFC-0122's `@drops_only`, which was then
replaced by drop checking by type; it is kept for an unsafe drop promise a later RFC may add.
