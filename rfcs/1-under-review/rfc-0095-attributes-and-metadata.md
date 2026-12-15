---
id: rfc-0095
title: "Attributes and Metadata"
date: '2026-07-09'
status: under-review
updated: '2026-12-15'
tracking: 'https://github.com/metel-lang/metel-core/issues/934'
bucket: extended
---

> **Status — under review (2026-12-15).** Pulled whole into `[v0.18.0] Lang items and metadata` by the language owner.
> Rewritten the same day: the sigil is `@` (decided 2026-12-15), and the text follows the current language. The
> 2026-08-23 move from `@` to `#` was made because the allocator RFCs had claimed `@`; that claim was refused on
> 2026-11-20 (metel-core#2116), and `@` is now free once native bindings become an attribute (RFC-0249, metel-core#2559).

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

1. **One syntax** for compiler hints, lints, deprecation, conditional compilation, representation, std's lang items and
   native bindings, and metadata that derivations read.
2. **Attributes are declared.** An attribute name resolves like any other name. The compiler's attributes are declared in
   std (`std.attr`); a library declares its own with `attribute` and they are imported like other items. An unknown
   attribute is an unresolved name, not a silent typo.
3. **Arguments are checked.** An attribute declares its parameters, and an argument list is checked like a call's, with
   values known when the program is compiled.
4. **Attributes are visible to comptime** once reflection exists (RFC-0092): a derivation reads `@display.skip` from the
   field it is attached to.
5. **Attributes do not change what a program means**, except the compiler attributes whose rows in the spec say they do
   (`@cfg`, `@repr`, `@lang_item`, `@native`).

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
- **`@` has no other meaning.** After `native(@..)` becomes `@native(..)` (RFC-0249), `@` appears only in attributes. The
  grammar's `NativeBinding` rule is removed.

### 2. Where attributes may appear

| Position | Example |
|---|---|
| Item declarations: `fun`, `struct`, `enum`, `aspect`, `type`, `extend`, `use`, a module | `@inline fun f() { .. }` |
| Items inside `extend` and `aspect` blocks | `@native("std.core.to_string") fun to_string(&self) -> String;` |
| Struct and record fields, enum variants and their fields | `@display.skip password_hash: String` |
| Function parameters | `fun f(@allow(unused) x: i64)` |
| A module, as its first item, applying to the module | `@module.allow(unused)` at the top of a file |
| `let` and `var` statements | `@allow(unused) let x := compute();` |

Not on expressions. An attribute that makes no sense in a position is rejected there: each attribute declares the
positions it accepts (section 3).

### 3. Declaring an attribute

An attribute is declared, and its name is resolved, imported and made public like any other item:

```metel
// std.attr, the compiler's attributes
pub attribute inline on fun;
pub attribute deprecated(note: String, since: Option<String> = None) on fun, struct, enum, aspect, type, field, variant;
pub attribute allow(lints: ..Lint) on any;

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
- **Namespaces.** `@display.skip` is the attribute `skip` from the module that `display` names in scope; attributes are
  imported with `use` like functions. A derivation usually declares its attributes in its own module, so
  `@serde.rename(..)` cannot collide with `@display.rename(..)`.
- **Compiler attributes** are declared in `std.attr` and in scope everywhere (the prelude). Their meaning is the compiler's:
  each one has a row in the spec (section 5). A user declaration with the same name shadows the prelude's only where it is
  imported explicitly, as for any prelude name.
- **Unknown names** are `T0003` (an unresolved name). Tools that want their own attributes (a formatter, a linter outside
  the compiler) declare them in a module of their own, so the compiler checks their spelling too.

### 4. What an attribute is at comptime

An attribute use is a value of a record type with the attribute's parameters as fields:
`@deprecated("use x")` is `.{ .note: "use x", .since: None }`. Once reflection exists (RFC-0092's `typeinfo`), the row of
a type carries each field's attributes as these values, and a derivation reads them:

```metel
comptime fun derive_display(comptime T: type) {
    for field in typeinfo(T).fields {
        if field.has(display.skip) { continue; }
        let label := field.get(display.rename).map(|r| r.name).unwrap_or(field.name);
        ..
    }
}
```

Until reflection exists (v0.19.0, Comptime), only the compiler reads attributes. The rule that arguments are comptime-known
values is what makes this later step need no change to the attribute surface.

### 5. The compiler's attributes

The initial set, each with its row in the spec:

| Attribute | Positions | Meaning | Owner |
|---|---|---|---|
| `@inline`, `@inline(never)`, `@cold` | `fun` | A hint; never changes behaviour | this RFC |
| `@must_use(note?)` | `fun`, `struct`, `enum` | Warns when a result is discarded | this RFC |
| `@deprecated(note, since?)` | declarations, fields, variants | Warns at each use outside the declaring module | this RFC |
| `@allow`, `@warn`, `@deny` | any | Lint levels for the annotated item | this RFC; lint names are listed by the compiler |
| `@cfg(predicate)` | declarations, fields, variants, `use`, statements | Section 6 | this RFC |
| `@doc(text)` | declarations, fields, variants | Documentation; see open question 3 | this RFC |
| `@repr(..)` | `struct`, `enum` | Representation | Layout and representation (#2515) |
| `@lang_item(key)` | declarations in std only | The compiler knows the item by `key` | RFC-0249 |
| `@native(key)` | functions, methods and opaque types in std only | The item's implementation is provided by the host | RFC-0249 |
| `@extern(abi)` | `fun` | Foreign function interface | Interop (RFC-0027, v0.20.0) |
| `@test` | `fun` | A test function | Later; reserved |

Attributes that only std may use (`@lang_item`, `@native`) are declared `std_only` in `std.attr`; using one elsewhere is
`T0045`, as RFC-0212 section 3 rules for std-only features today.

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

Under A the predicate language is the comptime expression language restricted to `std.build` values, so it is the same
condition a comptime `if` would test. Until comptime exists, the predicate is limited to comparisons of `std.build` values
with literals, `!`, `&&` and `||`.

### 7. What attributes cannot do

- **They do not generate code.** Code generation is comptime's (`emit`, RFC-0094) or a derivation's. `@derive` does not
  exist; derivation is requested with `derives` (RFC-0207).
- **They do not change types or ownership** unless their row says so (`@cfg` removes items, `@repr` fixes layout,
  `@lang_item` and `@native` are std's). A hint can be removed without changing what a program does.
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
| Doc comments (`///`) only, no `@doc` | Open question 3. |

---

## Interactions

- **RFC-0249.** `@lang_item` and `@native` are std-only attributes declared here; RFC-0249 defines them and retires
  `native(@..)` and the aspect properties.
- **RFC-0207, RFC-0238.** `derives` requests a derivation; derivations read field attributes (section 4).
- **RFC-0092, RFC-0094, RFC-0132.** Reflection, code generation and comptime values; attribute values are comptime
  records.
- **RFC-0248, RFC-0247.** Default and variadic parameters of attribute declarations.
- **RFC-0099.** Attribute paths (`@display.skip`) use the module path separator RFC-0099 settles.
- **Layout and representation (#2515).** `@repr`.
- **RFC-0026, RFC-0027.** `@extern` for foreign functions.
- **RFC-0212.** `T0045` for std-only attributes.

---

## Open questions

1. **`attribute` declarations or attribute types.** A separate declaration (proposed) or an ordinary record type marked
   as usable as an attribute.
2. **Inner attributes.** Whether a module-wide attribute is written as the module's first item (proposed) or with a
   separate form (Rust's `#![..]`).
3. **Documentation.** `@doc("..")` only, or `///` comments that mean `@doc`. Metel has no doc comments today.
4. **Lint names.** Whether lints are declared in std like attributes, so `@allow(unused)` resolves `unused` as a name.
5. **Attributes on expressions and blocks.** Excluded; a statement-level `@cfg` covers the common case.
6. **`@cfg` on fields and variants.** Allowed (proposed); a type then has a different row on different platforms, which
   derivations and reflection see.

---

## Decision

**Outcome:** *(pending)*
