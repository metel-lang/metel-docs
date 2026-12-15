---
id: rfc-0249
title: "Lang Items and Native Bindings"
date: '2026-11-23'
status: under-review
bucket: extended
updated: '2026-12-15'
tracking: 'https://github.com/metel-lang/metel-core/issues/2451'
---

> **Status — under review (2026-12-15).** Scheduled into `[v0.18.0] Lang items and metadata`. Revised the same day for
> the language owner's decisions: attributes use `@` (RFC-0095), and `native(@..)` becomes the `@native` attribute in the
> same batch (metel-core#2559). Decisions 3 to 5 of the stage's review (aspect properties, built-in types, key ownership)
> follow the recommendations the language owner was given; they are marked where they apply.

## Summary

Std marks the items the compiler depends on with two std-only attributes (RFC-0095):

- **`@lang_item(key)`**: the compiler knows this declaration by `key`, not by its name or module.
- **`@native(key)`**: the host provides this function, method or type, under `key`.

```metel
@lang_item("copy")
pub aspect Copy requires derived Clone, !Deinit { }

@lang_item("deinit")
pub aspect Deinit { fun deinit(self); }

@lang_item("option")
pub enum Option<T> derives Clone(T), Copy(T) { Some { value: T }, None }

@lang_item("i64") @native("std.core.i64")
pub type i64;                                        // an opaque host type

@native("std.core.println")
pub fun println<T: Display>(x: T);

extend i64: Display {
    @native("std.core.to_string") fun to_string(&self) -> String;
}
```

This replaces:

1. **The `implicit` and `auto` aspect properties** (RFC-0212). `implicit` is the definition of `Copy` under another
   name; the spec states what the `copy` lang item does in the ownership chapter. `auto` has no semantics.
2. **The `native(@path)` modifier** (`spec.functions.native-functions`, grammar `NativeBinding`), which is the only other
   use of `@` in the grammar.
3. **The string-keyed special cases** (`aspect_name == "Drop"` and its siblings) and the closed `builtins!` table of the
   current compiler. The new pipeline reads its lang items from std and has neither.
4. **Built-in types the compiler declares itself.** The primitives and `String` become std declarations (#2463).

`declared` and `derivable` stay aspect properties until meta-aspects are decided (section 5).

---

## Motivation

### 1. `implicit` is the definition of `Copy` under another name

RFC-0212 section 3 defines `implicit` as "a by-value use of a type satisfying the aspect copies its representation instead
of moving it". That is what `Copy` means. The constraints on the property (it must refine `Clone` through a `deriving`
super-aspect, std only, at most one per program) are the constraints of one aspect. A property that only one aspect can
have, in one crate, once, is a lang item.

### 2. The compiler identifies std items by spelling

The current compiler holds a closed table of 21 std items known by identity (`metel-frontend/src/identity/symbols.rs`) and
matches the rest by spelling: `"Drop"` (now `Deinit`) at about 17 sites, `"Clone"` at about 11, `"Send"` and `"Sync"`
although std declares neither, and about 164 type names such as `"i64"` and `"String"` (#2463). RFC-0206 rejected
spelling-keyed special cases against ADR-0054, ADR-0066 and ADR-0067 (resolution by identity). The rewrite should start
from identity.

### 3. No list of what the compiler assumes

Whether `Option` has a special `?` rule, `Range` a literal syntax, `Display` a use in string interpolation: those
assumptions are spread across the checker. A reader of `core.mtl` cannot tell which declarations the compiler depends on.

### 4. `native(@..)` uses the attribute sigil

With `@` as the attribute sigil (RFC-0095), `native(@std.core.println)` would put an attribute-like token inside a modifier.
A host binding is metadata about a declaration, which is what attributes are for.

---

## Proposal

### 1. `@lang_item(key)`

- **Std only.** Declared `std_only` in `std.attr` (RFC-0095 section 5); elsewhere it is `T0045`.
- **The key set is closed and defined by the spec**, not by std. An unknown key is an error.
- **One declaration per key per program.** A second one is an error at the second declaration.
- **Unused keys need no declaration.** Using a lang item that is not declared (the `copy` keyword with no `copy` item) is
  an error at the use.
- **Positions:** aspects, structs, enums, records, opaque types (section 3) and functions.

### 2. `@native(key)`

- **Std only**, like `@lang_item`.
- **Positions:** a function or method declared without a body (ending with `;`), and an opaque type (section 3).
- **The key is a string** naming the host implementation (`"std.core.println"`). It is not derived from the declaration's
  path, for the reason `@lang_item` is not: std can rename, move or re-export an item without breaking the binding. Several
  declarations may share a key when the host dispatches on the receiver (`to_string` for each primitive).
- **The rules of today's native declarations carry over:** every parameter is annotated, an omitted return type is `()`,
  and from the caller's side a native function is an ordinary function.
- **The `native` keyword is retired.** The grammar's `NativeBinding` rule is removed. Std's sources and the spec's examples
  are migrated when the new pipeline parses the attribute (#2559); the current interpreter keeps the old form.

### 3. Opaque host types

```metel
@lang_item("u8") @native("std.core.u8")
pub type u8;

@lang_item("string") @native("std.core.string")
pub type String;
```

A `type` declaration with no definition and a `@native` attribute declares an **opaque type**: its values exist, its
representation belongs to the host, and Metel code reaches them only through std's functions and aspect impls. Its kind
is `Sized` unless it says otherwise (RFC-0172, Storage contract), and its size and alignment are given by the Layout and
representation stage (#2515), which may let std see the layout of the primitives. Aspect impls stay ordinary std impls
(`extend i64: Copy;`); the operator impls come with Operators through aspects.

*(Decision 4 of the review, recommendation applied: this form is part of this RFC rather than a separate one.)*

### 4. The key set

Each key names what the compiler relies on, and the spec states that rule once, in the chapter it belongs to. This RFC
defines the mechanism and the keys the language has today. **An RFC that adds a compiler dependency on a std item adds
its key**, with the rule, in the same change. *(Decision 5, recommendation applied.)*

| Key | Declaration | What the compiler relies on | Owner |
|---|---|---|---|
| `copy` | `Copy` | By-value use duplicates; the `copy` class keyword; sealed `Copy` | ownership chapter, RFC-0206 |
| `clone` | `Clone` | The provided `Clone` for `Copy` types; derivation | RFC-0227, RFC-0234 |
| `deinit` | `Deinit` | Runs when a value ends; excluded from `Copy` | RFC-0284, RFC-0213 |
| `display` | `Display` | The bound of `print` and `println`; string interpolation | this RFC |
| `iterable` | `Iterable` | `for` loops | this RFC; RFC-0288 (#2455) |
| `from` | `From` | Conversions, including the numeric ones | this RFC |
| `boolean`, `char`, `i8` .. `u64`, `f32`, `f64`, `string` | The primitive types and `String` | Literals and their types | this RFC, #2463 |
| `list`, `option`, `result`, `range`, `range_inclusive` | The std types | Literals and the forms the checker gives them (`?` on `Option` and `Result`, range syntax) | this RFC |

Keys that v0.18.0's other RFCs are expected to add, listed so the set is reviewed as one:

| Keys | Owner |
|---|---|
| `box` | RFC-0289 |
| `deref`, `deref_var`, `index`, `index_var` | RFC-0242 |
| `ref`, `ref_var` (naming `&T` and `&var T` for std's impls) | RFC-0242, #2117 |
| `sized`, `unsized`, `str`, `slice` | RFC-0172, RFC-0124, RFC-0277 |
| `add`, `sub`, `mul`, `div`, `rem`, `neg`, `not`, the bit operators, `eq`, `partial_eq`, `ord`, `partial_ord`, `hash` | RFC-0011, RFC-0168, RFC-0062, RFC-0176 |
| `try` | the `Try` aspect RFC (#1637) |
| `discard`, `linear` | RFC-0089 |

`send` and `sync` are reserved for the concurrency RFCs.

### 5. Aspect properties

| Property | After this RFC |
|---|---|
| `implicit` | Removed: the `copy` lang item |
| `auto` | Removed: it has no semantics. A structural grant, if `Send`/`Sync` need one, comes with its own lang item |
| `declared` | Stays a property for now |
| `derivable` | Stays a property for now |

`declared` is available to user aspects (`declared aspect Validated`), so it needs a general form, and RFC-0237 (aspects as
comptime values) and RFC-0238 (derivation registration) propose meta-aspects for both. Those RFCs are drafts outside
v0.18.0, so the two properties stay until they are decided; replacing them then is a change of spelling, not of meaning.
*(Decision 3, recommendation applied.)*

### 6. Resolution

After name resolution the compiler builds its lang-item table, from key to declaration. Every rule that depends on a std
item reads the table; no rule names a std item by spelling or module path. This completes resolution by identity (ADR-0054,
ADR-0066, ADR-0067) for std items.

### 7. In Metel-Core

Lang items and native bindings name things; they change no rule of Metel-Core. Opaque host types are Core types whose
operations are host functions, which Core already has for `native` functions. No formal sketch is needed.

---

## The reversal

RFC-0206 section 8 and RFC-0212 section 7 rejected "a lang-item attribute for one aspect, or a compiler-known marker" as "an
exception keyed to a name", and chose declaration properties because the language owner prefers a general feature to an
exception. What changes is the generality: this is one registry for every std item the compiler depends on, and it removes
exceptions. `Deinit`, `Clone`, `From`, `Iterable`, the primitives and `Option` all take the same form, and so do the
host bindings. A property only one aspect could hold was itself the exception.

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep the properties | `implicit` duplicates `Copy`; `auto` has no semantics; the spelling-keyed sites are unaffected. |
| A lang item for `Copy` only | Leaves the other spelling-keyed items and the `builtins!` table as exceptions. |
| A closed table in the compiler (`builtins!`) | Identifies items but keeps the set in compiler source, not in std, and ties it to names. |
| Key derived from the declared name or path | Ties the compiler to a spelling and a module path. |
| A `lang` keyword, a `native` keyword | Keywords for std-only features; attributes exist for this (RFC-0095). |
| `@native` with the key derived from the declaration path | Breaks when std moves an item, and cannot share one host function between impls. |
| `native type` as its own declaration form (#2463) | A keyword for one std-only form; an attribute on `type` says the same. |

---

## Interactions

- **RFC-0095.** The attribute syntax, `std.attr` and `T0045` for std-only attributes.
- **RFC-0212** (implemented). Superseded when this RFC is accepted, except `declared` and `derivable` (section 5). Its
  provenance rule and `T0045` carry over.
- **RFC-0206** (implemented). Section 8's rejection of the lang-item form is reopened (see above); section 2 is unchanged.
- **RFC-0284** (implemented). `Deinit` is the `deinit` lang item.
- **RFC-0237, RFC-0238** (drafts). Meta-aspects would later replace `declared` and `derivable`.
- **RFC-0172, #2515.** Kinds and layout of opaque host types.
- **RFC-0244** (implemented). The `copy` keyword's lookup goes to the `copy` lang item.
- **#2559.** The migration of `native(@..)`.
- **ADR-0054, ADR-0066, ADR-0067.** Resolution by identity.

---

## Costs

- **A second source of truth for the key set.** The spec defines the keys; std attaches them. A typo in std is an error
  when std is loaded.
- **Std is coupled to the compiler.** Moving a lang item is no longer a free edit. That is already true for the built-ins;
  the attribute makes it visible.
- **Migration.** `core.mtl`'s properties, every `native(@..)`, and the spec's aspect-property and native-function
  chapters change. The implementation is in the new pipeline (#2553, #2559).

---

## Open questions

1. **Keys as strings or identifiers.** `@lang_item("copy")` (proposed) or `@lang_item(copy)` resolving against a std enum of
   keys, which would make a typo a name error.
2. **Separate compilation.** Provenance and the lang-item table are carried in compiled artifacts (RFC-0212 open
   question 6).
3. **User lang items.** Out of scope: a second std is not a supported configuration.

---

## Decision

**Outcome:** *(pending)*
