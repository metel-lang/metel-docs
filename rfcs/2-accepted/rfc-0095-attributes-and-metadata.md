---
id: rfc-0095
title: "Attributes and Metadata"
date: '2026-07-09'
status: accepted
updated: '2026-12-15'
tracking: 'https://github.com/metel-lang/metel-core/issues/934'
bucket: extended
---

> **Status — under review (2026-12-15).** Pulled whole into `[v0.18.0] Lang items and metadata` by the language owner.
> Rewritten the same day: the sigil is `@` (decided 2026-12-15), and the text follows the current language. The
> 2026-08-23 move from `@` to `#` was made because the allocator RFCs had claimed `@`; that claim was refused on
> 2026-11-20 (metel-core#2116), and `@` is now free once native bindings become an attribute (RFC-0249, metel-core#2559).
>
> **Accepted 2026-12-15** with the language owner's decisions: `attribute` declarations, `///` comments as `@doc`, lang
> items as one attribute per key (`@lang.copy`, RFC-0249). The other open questions follow the proposals. Revised the
> same day before integration: **lints are deferred** (`@allow`, `@warn` and `@deny` are reserved for a lint RFC), an
> attribute is a comptime function without a body (section 4), and `@cfg` has a fixed evaluator (section 6).
>
> **Path separator.** An attribute path uses the module path separator: `@display::skip` today, `@display.skip` once
> RFC-0099 is integrated. Examples here use `.`.

> **Status — accepted (2026-12-15).** v0.18.0 Lang items and metadata: language owner's decisions recorded 2026-12-15

## Summary

An **attribute** is metadata attached to a declaration, written `@name` or `@name(arguments)` directly before it:

```metel
@inline
fun fast_path(n: i64) -> i64 { n * 2 }

@deprecated("use `Point::origin()`")
pub fun zero() -> Point { Point(x = 0, y = 0) }

struct User {
    id: i64,
    @display.skip
    password_hash: String,
    @display.rename("full name")
    name: String,
}

@cfg(target.os == "linux")
fun platform_init() { .. }
```

1. **One syntax** for compiler hints, deprecation, conditional compilation, representation, std's lang items and
   native bindings, and metadata that derivations read.
2. **Attributes are declared.** An attribute name resolves like any other name. The compiler's attributes are declared in
   std (`std.attr`); a library declares its own with `attribute` and they are imported like other items. An unknown
   attribute is an unresolved name, not a silent typo.
3. **Arguments are checked.** An attribute declares its parameters, and an argument list is checked like a call's, with
   values known when the program is compiled.
4. **Attributes are visible to comptime** once reflection exists (RFC-0092): a derivation reads `@display.skip` from the
   field it is attached to.
5. **Attributes do not change what a program means**, except the compiler attributes whose rows in the spec say they do
   (`@cfg`, `@repr`, the lang items `@lang.*`, `@native`).

---

## Motivation

Directives accumulate as keywords (`native(@..)`, the aspect properties `declared`, `derivable`, `implicit`), as magic
names that the compiler matches by spelling (RFC-0249 motivation 2), or as comments. Each new one is a grammar change and an
exception. One attribute form gives them a single place in the grammar, a single rule for where they may appear, and a
single way to be looked up.

Derivations need metadata. A `derives Display` that should skip a field, or a serializer that should rename one, needs
per-field configuration next to the field. Rust's derive macros read sibling attributes (`#[serde(rename = "..")]`); Java,
C# and Kotlin read annotations by reflection. Metel's derivations (RFC-0207's `derives` clause, RFC-0238's registration)
will do the same through comptime reflection, so the attribute surface should be designed for that reader from the start.

---

## Proposal

### 1. Syntax

```text
Attribute      → "@" AttrPath ( "(" AttrArguments? ")" )?
AttrPath       → IDENT ( "." IDENT )*
AttrArguments  → AttrArgument ( "," AttrArgument )* ","?
AttrArgument   → ( IDENT "=" )? Expression          // checked as a comptime-known value (section 4)
```

- **Before the item.** Attributes are written directly before what they annotate and apply to it. Several may stack, on
  one line or one per line; their order does not matter unless an attribute's row says it does.
- **No brackets.** `@inline`, not `@[inline]`: the sigil marks the start and the item that follows marks the end.
- **Arguments** follow call syntax: positional, then named (`@deprecated("use x", since = "0.19")`).
- **`@` has no other meaning.** After `native(@..)` becomes `@native` (RFC-0249), `@` appears only in attributes. The
  grammar's `NativeBinding` rule is removed.

### 2. Where attributes may appear

| Position | Example |
|---|---|
| Item declarations: `fun`, `struct`, `enum`, `aspect`, `type`, `extend`, `import` | `@inline fun f() { .. }` |
| Items inside `extend` and `aspect` blocks | `@native fun to_string(&self) -> String;` |
| Struct and record fields, enum variants and their fields | `@display.skip password_hash: String` |
| Function parameters | `fun run(@cli.flag("verbose") verbose: boolean)` |
| A module: at the top of the file, before its imports, each ending with `;` | `@doc("Parsing utilities.");` |
| `let` and `var` statements | `@cfg(debug) let trace := Trace::new();` |

A module attribute ends with `;` because it annotates no item: the `;` is what tells it apart from an attribute on the
first declaration. Not on expressions or blocks. An attribute that makes no sense in a position is rejected there: each attribute declares the
positions it accepts (section 3).

### 3. Declaring an attribute

An attribute is declared, and its name is resolved, imported and made public like any other item:

```metel
// std.attr, the compiler's attributes
pub attribute inline on fun;
pub attribute deprecated(note: String, since: Option<String> = None) on fun, struct, enum, aspect, type, field, variant;

// a library's own
pub attribute skip on field;
pub attribute rename(name: String) on field, variant;
```

- **`on`** lists the positions the attribute accepts (`fun`, `struct`, `field`, `variant`, `param`, `let`, `module`,
  `any`, ...).
- **Parameters** are typed, may have defaults (RFC-0248) and may be variadic (RFC-0247). An argument must be known when the
  program is compiled: a literal, a path to a `comptime` value, an enum variant, or, once comptime exists, any comptime
  expression (RFC-0132).
- **Repetition.** An attribute may be written once per item unless it is declared `repeatable`.
- **Namespaces.** `@display.skip` is the attribute `skip` from the module that `display` names in scope. A derivation usually declares its attributes in its own module, so
  `@serde.rename(..)` cannot collide with `@display.rename(..)`. Attributes are imported with `import`, like functions.
- **Compiler attributes** are declared in `std.attr` and in scope everywhere (the prelude). Their meaning is the compiler's:
  each one has a row in the spec (section 5). A user declaration with the same name shadows the prelude's only where it is
  imported explicitly, as for any prelude name.
- **Unknown names** are `T0003` (an unresolved name). Tools that want their own attributes (a formatter, a linter) declare them in a module of their own, so the compiler checks their spelling too.

### 4. What an attribute is at comptime

**An attribute is a comptime function without a body.** `attribute rename(name: String) on field` behaves as
`comptime fun rename(name: String) -> .{ .name: String }`, and a use, `@display.rename("x")`, is a call evaluated when the
program is compiled, whose result is attached to the annotated item. So:

- **Parameters are written static parameters** (RFC-0293). Every parameter of an attribute is supplied by the use and
  known at compile time, whatever its sort: a value (`@deprecated("use x")`), a label (`@index(.id)`) or a type
  (`@repr(u8)`).
- **Arguments.** Until comptime exists (v0.19.0), an argument is a literal, an enum variant or a path to a constant. Once
  it exists, any comptime expression.
- **Arguments do not mention the annotated item's generic parameters.** An attribute is evaluated once per declaration,
  not once per instantiation: `@repr(align = size_of(T))` on `struct S<T>` is an error. Reflection therefore sees one
  value for every instantiation.
- **The value.** A use is a record with the parameters as fields: `@deprecated("use x")` is
  `.{ .note: "use x", .since: None }`.

Once reflection exists (RFC-0092's `typeinfo`), each item and field carries its attribute values, and the attribute's
declaration is the key a derivation queries with:

```metel
comptime fun derive_display(T: type) {
    for field in typeinfo(T).fields {
        if field.has(display.skip) { continue; }
        let label := field.get(display.rename).map(|r| r.name).unwrap_or(field.name);
        ..
    }
}
```

- **A derivation reads attributes; an attribute never triggers one.** That is `derives` (RFC-0207). Because attributes
  are declared, a derivation's own attributes are checked at every use: `@serde.renam` is an error, not ignored.
- **Generated code may carry attributes.** Declarations that `emit` (RFC-0094) produces may have attributes (a generated
  `@doc`). Comptime code cannot add an attribute to an existing item: attributes are fixed where the item is declared.

Until reflection exists, only the compiler reads attributes. The rules above are what make that later step need no
change to the attribute surface.

### 5. The compiler's attributes

The initial set, each with its row in the spec:

| Attribute | Positions | Meaning | Owner |
|---|---|---|---|
| `@inline`, `@inline(never)`, `@cold` | `fun` | A hint; never changes behaviour | this RFC |
| `@must_use(note?)` | `fun`, `struct`, `enum` | Warns when a result is discarded | this RFC |
| `@deprecated(note, since?)` | declarations, fields, variants | Warns at each use outside the declaring module | this RFC |
| `@allow`, `@warn`, `@deny` | any | Lint levels; reserved | A lint RFC (deferred, section 5a) |
| `@cfg(predicate)` | declarations, fields, variants, `import`, statements | Section 6 | this RFC |
| `@doc(text)` | declarations, fields, variants | Documentation; `///` comments are written for it (section 5b) | this RFC |
| `@repr(..)` | `struct`, `enum` | Representation | Layout and representation (#2515) |
| `@lang.copy`, `@lang.option`, .. | declarations in std only, each key its own positions | The compiler knows the item as that lang item | RFC-0249 |
| `@native` | functions, methods and opaque types in std only | The item's implementation is provided by the host | RFC-0249 |
| `@extern(abi)` | `fun` | Foreign function interface | Interop (RFC-0027, v0.20.0) |
| `@test` | `fun` | A test function | Later; reserved |

Attributes that only std may use (the lang items in `std.lang`, `@native`) are declared `std_only`; using one elsewhere is
`T0045`, as RFC-0212 section 3 rules for std-only features today.

#### 5a. Lints are deferred

Metel has no lint mechanism and none is designed, so this RFC does not specify lints. `@allow`, `@warn` and `@deny` are
reserved names in `std.attr`, and using one is an error until a lint RFC defines them. The planned direction, decided
2026-12-15, is that lints are declared in std and resolved as names, so a misspelled lint is an error.

`@deprecated` and `@must_use` produce warnings, which cannot be silenced until lints exist.

#### 5b. Documentation comments

A comment starting with `///` is documentation for the declaration, field or variant that follows. Consecutive `///`
lines form one text, and the compiler reads them as `@doc("..")` with that text:

```metel
/// Returns the origin.
/// The result is always `Point(x = 0, y = 0)`.
pub fun origin() -> Point { .. }
```

`@doc` itself stays available, for documentation that comptime code generates. Both on one declaration is an error.
Ordinary `//` comments are unchanged.

### 6. Conditional compilation

`@cfg(predicate)` removes the annotated item before name resolution when the predicate is false. The predicate is a
boolean expression over the build configuration, std's `comptime` values in `std.build` (`target.os`, `target.arch`,
`target.pointer_width`, `feature("name")`, `debug`):

```metel
@cfg(target.os == "windows")
fun open_console() { .. }

@cfg(!(target.os == "windows"))
fun open_console() { .. }
```

| Option | For | Against |
|---|---|---|
| **A. `@cfg` on items and statements, comptime `if` inside bodies** (proposed) | An item can vanish before name resolution, so two platform versions of one function, and imports that exist only on one platform, are allowed; inside a body comptime `if` is the one mechanism | Two forms over one set of values |
| **B. Comptime `if` only** (Zig) | One mechanism | Cannot remove a declaration or an import; every platform's version must type-check everywhere |
| **C. `@cfg` only** (Rust) | One form | Bodies fill with attributed blocks; duplicates comptime `if` |

`@cfg` runs before name resolution, and evaluating a comptime expression needs resolved names, so two rules hold
permanently, not only until comptime exists:

- **A fixed evaluator.** The predicate is a comparison of `std.build` values with literals, combined with `!`, `&&` and
  `||`, evaluated by the compiler directly. It never calls a comptime function.
- **`@cfg` is resolved from the prelude only.** It cannot be shadowed, renamed or imported under another name, because it
  runs before imports are resolved and imports may carry it.

Comptime `if` inside a body runs after type checking, and both branches are checked. `@cfg` is therefore the only way to
make code that does not compile on a platform disappear.

### 7. What attributes cannot do

- **They do not generate code.** Code generation is comptime's (`emit`, RFC-0094) or a derivation's. `@derive` does not
  exist; derivation is requested with `derives` (RFC-0207).
- **They do not change types or ownership** unless their row says so (`@cfg` removes items, `@repr` fixes layout,
  the lang items and `@native` are std's). A hint can be removed without changing what a program does.
- **They are not macros.** An attribute cannot take the item it annotates as input and replace it.

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| `#name` (this RFC from 2026-08-23 to 2026-12-15) | Chosen only because the allocator RFCs had claimed `@`; that claim was refused (#2116). `#` reads as a comment to users of Python, shell and Ruby. |
| `#[name]` (Rust) | Brackets add nothing when attributes stack before an item. |
| Free-form attributes (Rust before tool attributes; Python decorators taking anything) | A typo is silent, and two libraries can use one name with different meanings. Declared attributes catch both. |
| Attributes as ordinary types (Java's `@interface`, C# attribute classes, Kotlin `annotation class`) | Close to the proposal. A separate `attribute` declaration keeps positions (`on ..`) and std-only rules out of the type system, and its value is a plain record. |
| Keywords per directive (`inline fun`, `native(..)`) | Each one is a grammar change; the aspect properties RFC-0249 retires show where that leads. |
| Doc comments (`///`) only, no `@doc` | Generated documentation would have no form. |
| `@doc` only, no `///` | Long documentation inside string arguments is awkward to write and read. |
| Lints in this RFC (`lint` declarations, `std.lint`) | Nothing would implement them; deferred to a lint RFC (section 5a). |
| Module attributes with their own form (Rust's `#![..]`) | A second attribute syntax; a trailing `;` is enough. |

---

## Interactions

- **RFC-0249.** The lang-item attributes (`std.lang`) and `@native` are std-only attributes; RFC-0249 defines them and
  retires `native(@..)` and the aspect properties.
- **RFC-0207, RFC-0238.** `derives` requests a derivation; derivations read field attributes (section 4).
- **RFC-0092, RFC-0094, RFC-0132.** Reflection, code generation and comptime values; attribute values are comptime
  records.
- **RFC-0293.** Attribute parameters are written static parameters (section 4).
- **RFC-0248, RFC-0247.** Default and variadic parameters of attribute declarations.
- **RFC-0099.** Attribute paths (`@display.skip`) use the module path separator RFC-0099 settles.
- **Layout and representation (#2515).** `@repr`.
- **RFC-0026, RFC-0027.** `@extern` for foreign functions.
- **RFC-0212.** `T0045` for std-only attributes.

---

## Open questions

Decided 2026-12-15 (language owner, with the proposals applied where noted):

1. ~~`attribute` declarations or attribute types.~~ `attribute` declarations (section 3).
2. ~~Inner attributes.~~ At the top of the file, ending with `;` (section 2; proposal, refined because Metel has no module
   declaration to put them on).
3. ~~Documentation.~~ `///` comments, read as `@doc` (section 5b).
4. ~~Lint names.~~ Deferred with lints to a lint RFC; the direction is declared names (section 5a).
5. ~~Attributes on expressions and blocks.~~ Excluded (proposal).
6. ~~`@cfg` on fields and variants.~~ Allowed (proposal); a type's row can differ between platforms.

Conditional compilation follows option A of section 6 (proposal).

---

## Decision

**Outcome:** accepted, 2026-12-15 (language owner). Sections 1 to 7 as written, with the decisions above.
