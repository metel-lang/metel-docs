---
id: rfc-0249
title: "Lang Items and Native Bindings"
date: '2026-11-23'
coverage:
  "1": { spec: "spec.attributes.lang-items.legality-1" }
  "2": { spec: "spec.functions.native-declarations.legality-1" }
  "3": { spec: "spec.functions.opaque-host-types.legality-1" }
  "4": { spec: "spec.attributes.lang-items.legality-4" }
  "5": { spec: "spec.declarations.aspects.aspect-declaration-properties.legality-5" }
  "6": { spec: "spec.attributes.lang-items.legality-6" }
  "6a": { kind: untestable, reason: "A schedule of when each check of sections 1 to 3 becomes enforceable; it states no rule of its own." }
  "6b": { kind: untestable, reason: "The migration plan; the spec changes it lists are the rules of sections 1 to 5." }
  "7": { kind: untestable, reason: "States that Metel-Core gains no construct; no rule." }
status: integrated
bucket: extended
updated: '2026-12-17'
tracking: 'https://github.com/metel-lang/metel-core/issues/2451'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2553'
impl_status: not-started
---

> **Status — under review (2026-12-15).** Scheduled into `[v0.18.0] Lang items and metadata`. Revised the same day for
> the language owner's decisions: attributes use `@` (RFC-0095), and `native(@..)` becomes the `@native` attribute in the
> same batch (metel-core#2559). Decisions 3 to 5 of the stage's review (aspect properties, built-in types, key ownership)
> follow the recommendations the language owner was given; they are marked where they apply. **Keys are attributes**
> (language owner, 2026-12-15): each lang item is its own std-only attribute in `std::lang` (`@lang::copy`), declared as a
> comptime function with an item receiver (RFC-0095 as revised the same day), replacing the
> string-keyed `@lang::copy` of the first revision.
>
> **`@native` takes no key** (language owner, 2026-12-15, before integration): the host binding is identified by the
> declaration's own path, as a lang item is by its declaration, and the host checks signatures (section 2).

> **Status — accepted (2026-12-15).** v0.18.0 Lang items and metadata: language owner's decisions recorded 2026-12-15

> **Status — integrated (2026-12-17).** spec text landed in reference/spec (stage Lang items and metadata); implementation tracked by metel-core#2553

## Summary

Std marks the items the compiler depends on with two std-only attributes (RFC-0095):

- **`@lang::key`**: the compiler knows this declaration as the lang item `key`, not by its name or module. Each key is an
  attribute of its own, declared in `std::lang`.
- **`@native`**: the host provides this function, method or type; the binding is the declaration's own path.

```metel
@lang::copy
pub declared derivable aspect Copy requires derived Clone, !Deinit { }

@lang::deinit
pub aspect Deinit { fun deinit(self); }

pub enum Option<T> derives Clone(T), Copy(T) {
    @lang::some Some { pub value: T },
    @lang::none None,
}

@lang::i64 @native
pub copy type i64;                                   // an opaque host type; `copy` grants Copy here

@native
pub fun println<T: Display>(x: T);

extend i64: Display {
    @native fun to_string(&self) -> String;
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
assumptions are spread across the checker. A reader of `core::mtl` cannot tell which declarations the compiler depends on.

### 4. `native(@..)` uses the attribute sigil

With `@` as the attribute sigil (RFC-0095), `native(@std.core.println)` would put an attribute-like token inside a modifier.
A host binding is metadata about a declaration, which is what attributes are for.

---

## Proposal

### 1. Lang items are attributes in `std::lang`

Each key is a std-only attribute declared in the module `std::lang` with RFC-0095's bodyless `attribute` declaration,
whose receiver is the kind of item the key accepts (RFC-0095 section 2):

```metel
// std::lang
@std_only pub attribute copy(self: meta::Aspect);
@std_only pub attribute deinit(self: meta::Aspect);
@std_only pub attribute display(self: meta::Aspect);
@std_only pub attribute some(self: meta::Variant);
@std_only pub attribute i64(self: meta::Type);
..
```

```metel
@lang::copy
pub declared derivable aspect Copy requires derived Clone, !Deinit { }
```

- **A key is a resolved name.** `@lang::copy` resolves like any attribute (RFC-0095 section 5), so a misspelled key is an
  unresolved name (`T0003`), and a key on the wrong kind of item (`@lang::copy` on a struct) is a type error on its
  receiver.
- **Std only.** Each key is marked `@std_only` (RFC-0095 section 6); used outside std it is `T0045`.
- **`std::lang` is the compiler's table.** Every declaration the compiler gives meaning to lives there: the lang keys
  of this RFC and the compiler's attributes of RFC-0095 section 6 (`native`, `std_only`, `inline`, `deprecated`, `repr`,
  ..). `std::attr` re-exports the ones user code writes, so `@inline` still comes from the prelude and resolves to
  `std::lang::inline` by identity. Each entry is identified by its name in `std::lang` when declarations are registered
  (RFC-0294 section 2, step 2), before any name is resolved or any tag read; uses are then matched by resolved identity,
  so `@native` and `@std_only` need no bootstrap of their own. *(Adversarial review, 2026-12-17.)*
- **The key set is closed and defined by the spec.** The compiler finds the module `std::lang` by its path, the one fixed
  name it relies on, and maps each attribute declared there to the spec's rule for that key or compiler attribute. When std is loaded, a key
  the spec does not define, or a spec key that `std::lang` does not declare, is an error. The set is the integrated key
  table of the language version the compiler implements; std and the compiler ship together, so the check compares std
  against the compiler's own table. Keys listed as expected from other RFCs (section 4) join it when those RFCs are
  integrated.
- **How std is loaded.** Std is embedded source, compiled into the binary, not a module "seeded by the runtime".
  `std::core`, `std::lang`, `std::attr` and `std::meta` refer to each other in a cycle (`core` tags its items with
  `lang`'s keys and `attr`'s `@native`; `lang`'s keys use `meta`'s receivers and `attr`'s `@std_only`; `attr` uses
  `core`'s `Option`), which RFC-0294 allows for every program: declarations are registered before names are resolved.
  The compiler attributes std uses on itself are bodyless and recognized by resolved identity, not evaluated, so no
  evaluation cycles. The checks of this RFC run after std's names are resolved, as queries (RFC-0294 section 2):
  lang keys, `@native` and `@std_only` are recognized first; the key set, key declarations and item shapes are checked
  once the signatures they inspect are complete; native bindings and host signatures once the native declaration's
  signature is complete, including any compile-time value it mentions. *(Adversarial review, 2026-12-16; depends on RFC-0294 sections 1, 2 and 5 and on RFC-0297, which join the stage
  Lang items and metadata in v0.18.0, 2026-12-17.)*
- **Each key declaration is checked.** When std is loaded, every lang key in `std::lang` must be bodyless, marked
  `@std_only`, and take only its receiver, of the kind section 4 gives for that key; every compiler attribute there must
  have the signature its RFC-0095 section 6 row gives. Anything else is an error at the
  declaration.
- **Each tagged item is checked against its key's shape.** Section 4 gives, for each key, a reference declaration, the
  shape the compiler relies on. When std is loaded, an item whose shape does not match is an error at the item, so a wrong item can never reach
  a rule that assumes the shape (`@lang::some` on a variant with no field is rejected before any `?` is checked). The
  compiler relies on the variants that carry `some`, `none`, `ok` and `err`, not on the enums' declarations or the
  variants' names, as Rust marks `Some` and `None` as lang items of their own. *(Adversarial review, 2026-12-16;
  variant keys, seventh stage review.)*
- **One declaration per key, one key per declaration.** A second item with the same key is an error at the second, and
  a declaration carrying two keys (`@lang::u8 @lang::i64 pub copy type Word;`) is an error: two roles would share one
  type.
- **Every key is required.** When std is loaded, each key of the set must be carried by exactly one item, whether or not
  any code uses it. Some keys are used implicitly (`deinit` when a value ends), so a missing key would otherwise change
  behaviour silently. Std and the compiler ship together, so no configuration lacks a key. *(Adversarial review,
  2026-12-16; this replaces "unused keys need no item".)*
- **The keys are not in the prelude.** `std::lang` is imported by the std modules that attach keys; user code never needs
  it.

### 2. `@native`

```metel
@native pub fun println<T: Display>(x: T);                     // binds std::core::println
extend String { @native pub fun len(&self) -> i64; }           // binds std::core::String::len
extend u32: From<i64> { @native fun from(value: i64) -> u32; }  // binds std::core::u32::From<i64>::from
extend u32: From<Char> { @native fun from(value: Char) -> u32; } // binds std::core::u32::From<Char>::from
extend<T: Display> List<T>: Display {
    @native fun to_string(&self) -> String;                    // binds std::core::List<_0>::Display::to_string
}
```

- **Only where the binding can be written.** `@native` goes on a module-level declaration or on a member of a
  module-level `extend` block whose target mentions no block-local type; the target may be any type pattern the binding
  encodes (a nominal type, a structural type such as `[T]` or a tuple, or a bare parameter `_0`). A block-local `fun`,
  or a member of an `extend` whose target names a block-local type, has no binding the host can write, so `@native` on
  it is an error, as Rust's `extern` blocks are module items. *(Tenth to twelfth stage reviews, 2026-12-17.)*
- **Declared** in `std::lang` as `@std_only pub attribute native<I: meta::Native>(self: I);`, where the aspect
  `meta::Native` is implemented by `Fun` and `Type` (RFC-0095 sections 2 and 3), and by `ComptimeFun` once RFC-0298
  adds comptime functions.
- **Positions:** a function, or a method in an `extend` block, declared without a body (ending with `;`), an opaque type
  (section 3), and a
  comptime function without a body, which is how std declares the compile-time operations the host provides
  (`@native pub comptime fun size_of(T: type) -> u64;`, invoked `@size_of(i64)`). A `@native` item with a body is an
  error. A method or associated type declared in an aspect is a `meta::AspectFun` or `meta::AspectType`, which does not
  implement `meta::Native`, so `@native` there is a receiver type error: an aspect member is a requirement on every
  implementation and has no binding; the impls' methods are marked `@native` instead (adversarial review, 2026-12-16).
- **No key.** The binding is the declaration's identity. Nothing is spelled twice, so a binding cannot be misspelled. This is the lang items' principle, identity rather than spelling, applied to an open set: the native set
  is the host's, not the spec's, so it is not a set of declared attributes.
  **A binding is a structured identity, not a path.** It has three parts, each made of resolved declarations, and two
  bindings are the same exactly when the parts are equal:

  | Part | `extend u32: From<i64>` | `extend<T: Display> List<T>: Display` | `extend<T: Bound> T: Source` |
  |---|---|---|---|
  | Target pattern | `std::core::u32` | `std::core::List<_0>` | `_0` |
  | Aspect instance (none for inherent impls and free items) | `std::core::From<std::core::i64>` | `std::core::Display` | `std::core::Source` |
  | Member | `from` | `to_string` | `read` |

  The paths below (`std::core::u32::From<i64>::from`) are how the RFC, diagnostics and the host's table display a
  binding; they are not the identity, and a blanket impl's target (`_0`) has no path at all. The host builds the same
  structure from its own table and never parses paths. *(Adversarial review, 2026-12-16.)*

  - **A free function or opaque type:** its resolved path, `std::core::println`; no target or aspect.
  - **A method of an inherent `extend`:** the target type with its type arguments, then the method:
    `std::core::String::len`; `std::core::W<i64>::which` and `std::core::W<String>::which` are two bindings.
  - **A method of an aspect impl:** the impl's identity (RFC-0228), meaning the target type and the aspect instance with
    their type arguments, then the method: `std::core::u32::From<i64>::from` and `std::core::u32::From<Char>::from` are
    two bindings. It has the same parts as an aspect-qualified call (RFC-0259), but is not that call: a call needs a
    value receiver (`x.conversions::Conv<i64>::conv()`), a binding has none.
  - **A generic impl's own type parameters** are numbered `_0`, `_1`, .. by first occurrence, reading the normalized
    target pattern and then the aspect instance left to right, not by declaration order. Renaming or reordering them
    does not change the binding: `extend<T: Display> List<T>: Display` binds `std::core::List<_0>::Display::to_string`,
    and `extend<A: Copy, B> Pair<A, B>: Serialize` and `extend<B, A: !Copy> Pair<A, B>: Serialize` both bind
    `Pair<_0, _1>`, so they collide as the uniqueness rule below requires. Records and rows are unordered, so the normalized pattern
    sorts their labels first: positional labels (`.0`, `.1`) numerically, then named labels by spelling. With that,
    `.{ .left: A, .right: B }` and `.{ .right: B, .left: A }` both read `.{ .left: _0, .right: _1 }` (adversarial
    review, 2026-12-17). A parameter occurring in neither is numbered after the others, in declaration order. The host signature keeps the declaration's order for static parameters and
    evidence; the compiler maps between the two (adversarial review, 2026-12-16).

  - **Resolved, not as written.** The binding is built from what the declaration means: paths resolved and type aliases
    expanded, so respelling an impl header does not change it.
  - **The impl's conditions are not part of the binding.** Two impls with the same target pattern and aspect instance
    whose conditions are disjoint (`extend<T: Copy> Wrapper<T>: Serialize` and `extend<T: !Copy> Wrapper<T>: Serialize`)
    would bind `std::core::Wrapper<_0>::Serialize::write` twice.

  **Two `@native` declarations with the same binding are an error when std is loaded.** The impls stay legal; only the
  binding is refused, and std routes such a method through a native free function, whose path is unique:

  ```metel
  extend<T: Copy> Wrapper<T>: Serialize { fun write(&self) { write_copy(self) } }
  @native fun write_copy<T: Copy>(w: &Wrapper<T>);
  ```

  Keying an aspect method by its target type and method name alone (`std::core::u32::from`) would give the impls of
  `From<i64>` and `From<Char>` one key with two signatures (found in review, 2026-12-15). Keying by the impl's conditions
  as well would bind every case, but needs a canonical form for bound lists; the uniqueness rule above is chosen instead
  (adversarial review, 2026-12-16).
- **The host checks signatures, in their elaborated form.** The host's table gives each binding's signature as the
  elaborated signature this section defines, not only its surface types; RFC-0293 section 9 may adopt the definition
  when it is integrated (v0.18.0 review, 2026-12-17). **A relation the signature cannot express yet is a trusted contract.** `List<T>::as_slice(&self) -> [T]` returns a
  view bounded by `self`'s backing storage, as the current spec says; the host check verifies its types, and the
  relation is recorded on the binding as its documented contract, trusted as rustc trusts an `extern` declaration's
  lifetimes, with a Pending marker naming the Storage contract stage (RFC-0124's slice model, metel-core#2452). When
  origins are integrated, the relation becomes part of the compared signature (stage review, 2026-12-17). The contract
  is not checked at callers: a view that outlives its list, or survives a `push` that reallocates it, is a gap of the
  current spec (`types/list.md`), not of this RFC, closed by the Storage contract stage (#2452, fourth stage review).
  **The comparison covers every component of the elaborated
  signature**, so origin constraints and effect rows are compared from the moment those features are integrated, as
  rustc checks each intrinsic's declared signature, regions included, against its own table. In v0.18.0 the case does
  not arise: no shipped checker allows returning or storing references (RFC-0122 section 10), and effect rows arrive in v0.19.0 (v0.18.0 review, language
  owner, 2026-12-17). An associated type the impl fixes is
  substituted first (`Self::Item` in `extend Lines: Iterable<String>` becomes `String`). A projection on a type
  parameter has no single value when std loads (`S::Item` in `@native fun first<S: Source<i64>>(s: &S) -> S::Item`), so
  it stays abstract, and the host routine resolves it through the evidence it receives (adversarial review, 2026-12-16).
  Projections are first normalized: one a bound fixes by equality (`S: Source<Item = i64>`, where `S::Item` is `i64`)
  is replaced by its value, as the type checker does. What remains is encoded canonically, by the aspect instance that declares the
  associated type, applied to the parameter, and that associated type's identity, not its name: `A::Meta` with
  `A: Attribute<K>` is "`AnyAttribute<K>::Meta` of `A`", Rust's `<A as AnyAttribute<K>>::Meta`. The route through
  super-aspects is not part of it, so a diamond (`Both` requiring `Left` and `Right`, each requiring `Source<i64>`)
  gives one encoding. Signatures are compared on these encodings. Which route the host uses to reach that evidence is a
  lowering detail fixed by one rule: the first route in declaration order, depth first; a slot's evidence carries its
  super-aspects' (adversarial review, 2026-12-17, twice). And a method's own generic parameters are static
  parameters numbered after the impl's `_0, _1, ..`, in their own scope. It has these parts:

  | Part | `println<T: Display>(x: T)` | `size_of(T: type) -> u64` | `log_close(h: &Handle)` |
  |---|---|---|---|
  | Stage | run time | compile time | run time |
  | Static parameters, with sorts | `T: type` | `T: type` | none |
  | Evidence, one per bound, in declaration order | `Display` at `T` | none | none |
  | Value parameters, with passing mode | `x: T`, by value | none | `h: Handle`, shared borrow |
  | Result | `()` | `u64` | `()` |

  When std is loaded, a `@native` declaration with no host entry, or whose signature differs from the entry's in any
  part, is an error naming the binding and the part; a host entry that no declaration binds is a warning for the host.
  A host routine registered without an evidence slot, or a compile-time routine registered as a run-time one, is caught
  here rather than as misread arguments. **A run-time routine may also be marked for compile time**, which declares it
  deterministic and free of effects; only such routines run during compile-time evaluation, destructors included
  (RFC-0132 section 4). `clock()`, `print` and `println` are run time only. *(Seventh stage review, language owner, 2026-12-17.)*
- **A by-value parameter moves into the host.** The host routine owns the value; the caller does not drop it
  afterwards. `&` and `&var` parameters are borrows, as in Metel. There is no `@native` `deinit`: a host representation is
  released only by its descriptor's destructor (section 3), and a `Deinit` impl is written in Metel, calling native
  helpers through borrows (`@native fun log_close(h: &Handle);`). After its body the value's parts end as RFC-0284 rules
  for every destructor; for an opaque type that part is the representation, ended by the descriptor. `@native` on the
  method that implements the `deinit` key's aspect (`extend T: Deinit { @native fun deinit(self); }`), identified by
  resolution, not by spelling, is an error suggesting this split; an unrelated method named `deinit` is unaffected, so one place releases a host resource (adversarial review,
  2026-12-17; this replaces native `deinit` on opaque types).
- **Native code is trusted.** These checks catch disagreements between std's declarations and the host's table. They do
  not prove the host's code correct: a host destructor that forgets to close a file still leaks. Native routines are
  trusted code, as library primitives are in the formal model (RFC-0241 section 5.4).
- **Sharing is the host's.** One host routine may serve several bindings (`to_string` for each primitive, the numeric
  `from` conversions) by being registered under each binding, each with its own signature.
- **Moving or renaming** a native declaration changes its path, so the host's table changes with it. Std and the host are
  one repository, so this is one change.
- **The rules of today's native declarations carry over:** every parameter is annotated, an omitted return type is `()`,
  and from the caller's side a native function is an ordinary function.
- **The `native` keyword is retired.** The grammar's `NativeBinding` rule is removed. Std's sources and the spec's examples
  are migrated when the new pipeline parses the attribute (#2559); the current interpreter keeps the old form.

### 3. Opaque host types

```metel
@lang::u8 @native
pub copy type u8;

@lang::string @native
pub type String;

extend u8: Display { @native fun to_string(&self) -> String; }
```

A `type` declaration with no definition and a `@native` attribute declares an **opaque type**: its values exist, its
representation belongs to the host, and Metel code reaches them only through std's functions and aspect impls. Its kind
is `Sized` unless it says otherwise (RFC-0172, Storage contract), and its size and alignment are given by the Layout and
representation stage (#2515), which may let std see the layout of the primitives.

**Each opaque type has a host descriptor:** its representation kind, its size, its alignment, whether its
representation can be copied bit for bit, and whether the host releases something when a value ends (a host
destructor). The kind is one of a closed set: `bool`, `char`, `int(bits, signed)`, `float(bits)`, or `opaque`. For
every kind but `opaque`, size and alignment follow from the kind, and a scalar key's kind is checked against the key
(section 4), so an `@lang::i32` registered as `float(32)` is rejected though both are 4 bytes. A descriptor may also
give a **static form** (how a static instance is laid out so that it is a valid value of the type, on which no
destructor ever runs), a *materialize* operation, which builds an owned value from it, and say whether its host
destructor **only releases memory**. Neither is used in v0.18.0, where a module-level constant used at run time has a `Copy` type and so is bit-copyable *(at integration, 2026-12-17: RFC-0297 allows constants of any type, `TEXT: String` read by an attribute included; only run-time uses need `Copy`)*
with no host destructor (RFC-0297 section 1); RFC-0132 section 2.1 uses both for constants of other types (`String`).
*(Stage reviews and design review, 2026-12-17.)* WebAssembly's value
types, JNI's and LLVM's primitives are likewise fixed by kind, not by size. *(Adversarial review, 2026-12-17.)* When
std is loaded:

- a type that implements `Copy` must be bit-copyable and have no host destructor, however `Copy` was granted: the
  `copy` keyword or `derives Copy` (RFC-0206 section 2). `pub copy type String;` is rejected;
- a type with a host destructor must not be `Copy`. The host destructor is how the opaque representation ends: the
  compiler runs it as the last step of the ordinary end-of-value chain, as it ends a field, and the move check makes it
  run once. It is not a `Deinit` impl, so `String: !Deinit` still holds, as the spec's rule that `!Deinit` is a claim
  about the type itself, not its contents, already says (adversarial review, 2026-12-16; this replaces the requirement
  of a `@native` `deinit`);
- size and alignment must agree with what the Layout and representation stage uses for the type.

| Example | Size | Alignment | Bit-copyable | Host destructor |
|---|---|---|---|---|
| `i64` | 8 | 8 | yes | none |
| `String` | 24 | 8 | no | frees the buffer |
| a host file handle | 8 | 8 | no | closes the file |

**An opaque type takes declaration clauses like any other named type:** a class keyword, a colon list and `derives`.
The primitives therefore grant `Copy`, a `declared` aspect, in their declaration (`pub copy type u8;`), as a user type
does. `copy` grants `Copy` and derived `Clone` (RFC-0206); for an opaque type the derived `Clone` is the provided `Clone`
of `Copy` types (RFC-0227), which copies the representation and needs no host function. Aspects that need code
(`Display`, `From`) are implemented in `extend` blocks with `@native` methods; the operator impls come with Operators
through aspects. **The operators the spec defines on `String` today**, `+` and `==`/`!=`, are intrinsic operations on
the type keyed `string`, as on the scalars, until Operators through aspects gives `String` its impls; a constant still
may not use them, since RFC-0297 section 1 admits operators on primitive scalars only (`"a" == "a"` in a constant waits
for RFC-0132). *(Twelfth stage review, 2026-12-17.)*
**An operator on primitive scalars stays an intrinsic operation** at every stage (the arithmetic,
bitwise, comparison and logical operators and unary `-` and `!`; `as` is not among them: it is a `From` call, as the
spec defines it), whatever impl
Operators declares for it: the impl names the operation, it does not replace it, so a constant built from scalar
operators is still evaluable with no call and no quota (RFC-0297 section 1), as Rust's built-in operators on primitives
are not trait calls in constant evaluation. *(Tenth stage review, 2026-12-17.)*

**Deriving on an opaque type.** `Copy` can be derived, and the `Clone` it provides copies the representation, which
the descriptor allows. No other derivation applies: derivations work field by field (RFC-0227, RFC-0234), and an opaque
type has no fields, so `derives Clone` without `Copy`, or `derives Eq`, is an error saying so. `Clone` for an opaque type
that is not `Copy` is written, with a host method:

```metel
@lang::string @native pub type String;
extend String: Clone { @native fun clone(&self) -> String; }
```

*(Adversarial review, 2026-12-16.)*

The exception that lets a `declared` aspect be implemented outside a declaration, in the aspect's defining module, now
covers types that have no declaration (tuples, arrays, references and anonymous records) and std's types when the
aspect is a user's: std cannot import a user module, so a user's `declared aspect Tagged` may still be granted to `i64`
in `Tagged`'s module, as the spec's fixture does today. A user type is granted a user aspect in its own declaration,
as now (twelfth stage review). *(At integration, 2026-12-17: the review's "even when the aspect is private to another
module" is not kept; such an aspect cannot be named there (visibility legality-1), so it cannot be granted.)* *(Adversarial review, 2026-12-16;
widened from "the primitives leave it" by the tenth stage review, 2026-12-17.)*

*(Decision 4 of the review, recommendation applied: this form is part of this RFC rather than a separate one.)*

### 4. The key set

Each key names what the compiler relies on, and the spec states that rule once, in the chapter it belongs to. This RFC
defines the mechanism and the keys the language has today. **An RFC that adds a compiler dependency on a std item adds
its key**, with the rule, in the same change. *(Decision 5, recommendation applied.)*

**A key's shape is a reference declaration**, written in Metel below, and the declaration std tags with the key must
match it: the comparison is the one section 2 defines for native signatures, applied to the whole declaration in its
elaborated form, so every component is compared and nothing outside the reference is allowed. **Visibility is not a
component**: it is the library's API, which the compiler never reads, so std's `pub copy type i64;` matches the reference
`copy type i64;`, and the public paths the spec guarantees (`std::core::i64`) stay std's obligation, as Rust's lang
items say nothing of `pub`. *(Eleventh stage review, 2026-12-17.)* Properties (`declared`,
`derivable`), class keywords, type parameters with their bounds, super-aspects (identity, arguments, polarity,
`derived`), methods with their elaborated signatures, associated types, variants and fields all take part, names
included, with two exceptions, which are what the key replaces: **the tagged declaration's own name and the names of
its own fields are not compared**, since the compiler reaches them through the key and by position, and type
parameters are compared up to renaming, as any signature comparison renames binders (written `_T` below). So std may
rename `Some { pub value: T }` to `Present { pub payload: T }` without a compiler change, as Rust's `Some` lang
item does not fix the variant's spelling; the public spelling is the library's API, not the compiler's. Method and
associated type names inside an aspect are compared, since the compiler calls them by name. *(Eighth stage review, 2026-12-17.)* A key's receiver is the kind of its reference declaration. **A key names the smallest declaration
the compiler relies on**, so the comparison pins nothing else: `for` and `?` rely on two variants of `Option` and two
of `Result`, so the keys are on those variants, and the enums' derives, methods and other declarations stay free.
*(Seventh stage review, 2026-12-17: whole-enum references pinned `Option`'s derives and field names, which no rule
reads, and would have had to change with the `Try` aspect.)* *(Design review of the stage's findings, language
owner, 2026-12-17: this replaces a prose list of constraints per row, which each review found incomplete: two roles on
one type, super-aspects, associated types, properties.)*

```metel
// reference declarations; `_T`-style names are type parameters, compared up to renaming
@lang::copy     declared derivable aspect Copy requires derived Clone, !Deinit { }
@lang::discard  aspect Discard { }
@lang::clone    derivable aspect Clone { fun clone(&self) -> Self; }
@lang::deinit   aspect Deinit { fun deinit(self); }
@lang::eq       aspect Eq { fun eq(&self, other: &Self) -> boolean; }
@lang::display  aspect Display { fun to_string(&self) -> String; }
@lang::iterable aspect Iterable<_T> { fun next(&var self) -> Option<_T>; }
@lang::from     aspect From<_S> { fun from(value: _S) -> Self; }
@lang::call_once aspect CallOnce<.._Args, _Ret> { fun call_once(self, args: .{ _Args }) -> _Ret; }
@lang::call_mut aspect CallMut<.._Args, _Ret> requires CallOnce<_Args, _Ret> { fun call_mut(&var self, args: .{ _Args }) -> _Ret; }
@lang::call     aspect Call<.._Args, _Ret> requires CallMut<_Args, _Ret> { fun call(&self, args: .{ _Args }) -> _Ret; }
@lang::i64 @native copy type i64;            // and boolean, char, i8 .. u64, f32, f64: `copy`, kind below
@lang::string @native type String;
// variant keys: the variant, inside an enum whose type parameters it names
enum _<_T> { @lang::some _ { pub _: _T }, @lang::none _, .. }     // `_`: names not compared; `..`: the rest is free
enum _<_T, _E> { @lang::ok _ { pub _: _T }, @lang::err _ { pub _: _E }, .. }
@lang::range    struct Range<_T> { _start: _T, _end: _T }   // and range_inclusive
```

`String` in a reference means the declaration tagged `string`, and `Option<_T>` the enum whose variants carry `some`
and `none`. The `..` in a variant key's reference is not syntax: it marks what the key does not pin. A `some`/`none`
pair, and an `ok`/`err` pair, must be in one enum, and that enum may have no other variant, since `?` and `for` match
exhaustively. A scalar key also fixes its
host descriptor's kind (section 3): `boolean` kind `bool`; `char` kind `char`; `iN`/`uN` kind `int(N, signed)`/`int(N,
unsigned)`; `f32`/`f64` kind `float(32)`/`float(64)`, IEEE 754 binary32/binary64 (sizes beyond these are the Layout and
representation stage's, #2515).

| Key | Declaration | What the compiler relies on | Owner |
|---|---|---|---|
| `copy` | `Copy` | By-value use duplicates; the `copy` class keyword; sealed `Copy` | ownership chapter, RFC-0206 |
| `discard` | `Discard` | The ownership chapter's `Discard` capability, supplied by the compiler, and its entailment from `Copy` (implementation pending, as the spec marks it) | this RFC; RFC-0089 takes it over |
| `clone` | `Clone` | The provided `Clone` for `Copy` types; derivation | RFC-0227, RFC-0234 |
| `eq` | `Eq` | `==` and `!=` on a type parameter bounded by `Eq` call its `eq` method (the generics chapter's rule today); `==` on concrete types is unchanged until Operators through aspects, which owns the rest of the key, as Rust's `eq` lang item serves `PartialEq` | this RFC; RFC-0011 takes it over |
| `deinit` | `Deinit` | Runs when a value ends; excluded from `Copy` | RFC-0284, RFC-0213 |
| `display` | `Display` | The bound of `print` and `println`; string interpolation | this RFC |
| `iterable` | `Iterable` | `for` loops | this RFC; RFC-0288 (#2455) |
| `from` | `From` | Conversions, including the numeric ones | this RFC |
| `call_once` | `CallOnce` | `once fun(..)` types; calling a value | this RFC; RFC-0232 |
| `call_mut` | `CallMut` | `var fun(..)` types | this RFC; RFC-0232 |
| `call` | `Call` | `fun(..)` types; closures and named functions as values | this RFC; RFC-0232 |
| `boolean`, `char`, `i8` .. `u64`, `f32`, `f64`, `string` | The primitive types and `String` | Literals and their types | this RFC, #2463 |
| `some`, `none` | `Option`'s variants | `for` loops (`Iterable::next`); `?` on options; the type of absent values | this RFC |
| `ok`, `err` | `Result`'s variants | `?` on results | this RFC |
| `range`, `range_inclusive` | The range types | Range syntax | this RFC |

**Every key names a current rule.** Each row's third column names the spec rule that relies on the key; a key no current
rule reads is not in the set, even if a later RFC is expected to need it (adversarial review, 2026-12-17). The
declarations are checked when std is loaded (section 1). **An RFC that adds a key gives its reference declaration with
it.**

Keys that v0.18.0's other RFCs are expected to add, listed so the set is reviewed as one. This table is informative: a
key is not part of the set until the RFC that owns it is integrated with it.

| Keys | Owner |
|---|---|
| `box` | RFC-0289 |
| `deref`, `deref_var`, `index`, `index_var` | RFC-0242 |
| `ref`, `ref_var` (`Ref` and `RefVar`, which `&T` and `&var T` desugar to, RFC-0067 section 1) | RFC-0242, #2117 |
| `sized`, `str`, `slice`, `array`, `coerce_unsized` (`unsized` dropped 2026-12-25: `T: ~Sized` needs no key of its own) | RFC-0172, RFC-0124, RFC-0277, #1123 |
| `add`, `sub`, `mul`, `div`, `rem`, `neg`, `not`, the bit operators, `partial_eq`, `ord`, `partial_ord`, `hash` | RFC-0011, RFC-0168, RFC-0062, RFC-0176 |
| `try` | the `Try` aspect RFC (RFC-0190, #1637); once `?` goes through `Try`, `ok` and `err` are dropped, and `some` and `none` stay for `for` loops and absent values, as Rust keeps `Some` and `None` as lang items after its `Try` trait |
| `list` | the RFC that gives the compiler a dependency on `List`, such as list literals; dropped from the set 2026-12-17 because no current rule relies on it |
| `linear` | RFC-0089 (`discard` is active, 2026-12-17: the current spec already relies on it) |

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
item reads the table; no rule names a std item by spelling or module path, except that the table is the module
`std::lang`. **The compiler reaches std only through `std::lang`:** a lang-keyed item, declared anywhere in std (`i64` and `Copy` in
`std::core`), through its key, and the declarations of `std::lang` itself, which are the keys, the compiler's
attributes and `std::meta`'s kinds of item; `std::meta` re-exports the kinds and `std::attr` the attributes. So
`std::lang` declares the attribute `i64`, the key, and never the type `i64`, and no name in it means two declarations.
*(Eleventh stage review, 2026-12-17: "declared in `std::lang`" was read as moving the keyed items there.)* A public path elsewhere (`std::attr::doc`,
`std::meta::Fun`) is the library's API; moving it changes nothing the compiler does. *(Tenth stage review, 2026-12-17.)* This completes resolution by identity (ADR-0054,
ADR-0066, ADR-0067) for std items.

### 6a. When the checks can be enforced

Every check of sections 1 to 3 is part of the contract. An implementation can enforce some of them as soon as it
implements this RFC; others guard a feature that must exist first, and are enforced when it does:

| Check | Enforceable |
|---|---|
| Bindings derived from identity; colliding bindings (section 2) | with this RFC |
| Key declarations and tagged items' shapes (sections 1, 4) | with this RFC |
| Signatures: static parameters, value parameters with passing modes, result (section 2) | with this RFC |
| Signatures: evidence slots and projections on type parameters (section 2) | with this RFC; observable once native routines receive evidence instead of inspecting runtime values |
| Opaque types: `copy` and host-destructor flags (section 3) | with this RFC |
| Signatures: stage (section 2) | with compile-time evaluation (RFC-0132) and the first native comptime function |
| Opaque types: size and alignment (section 3) | with the Layout and representation stage (#2515) |
| Ownership of by-value parameters (section 2) | testable once destructors run |

*(Adversarial review, 2026-12-16. The interpreter today has an untyped host table, `fn(&[Value], &Span)`, checked only
for coverage; none of these checks exists yet.)*

### 6b. Migration

Old host keys do not map one-to-one onto bindings: today one key often serves many declarations.

| Today (`core.mtl`) | Declarations | After this RFC |
|---|---|---|
| `native(@std.core.to_string)` | 13 primitive `Display` impls | 13 bindings: `std::core::i64::Display::to_string`, `std::core::u8::Display::to_string`, .. |
| `native(@std.core.i64_from)` | every `From<..>` impl targeting `i64` | one binding per impl: `std::core::i64::From<u8>::from`, `std::core::i64::From<f32>::from`, .. |
| `native(@std.core.string_len)` | `String::len` | `std::core::String::len` |
| `native(@std.fs.read_to_string)` | `std::fs::read_to_string` | `std::fs::read_to_string` |

- **A shared routine is registered under every binding it serves,** each with its own Core signature (section 2). The
  host's table expresses this with a macro over the list of types, not one hand-written entry per binding.
- **Signatures and behaviour do not change.** Each declaration keeps its spec signature (`String::len` returns `i64`)
  and each type keeps its aspects: a host destructor gives no `Deinit` impl, so `String: !Deinit` still holds
  (section 3). *(Adversarial review, 2026-12-16.)*
- **The old key names disappear.** `string_len`, `i64_from` and the like are not bindings, and nothing maps them; the
  `NativeKey` enum and its path lowering are replaced, not renamed.
- **One cutover.** The grammar (`NativeBinding` removed, `@native` added), std's sources, the host's table and the spec's
  native-function rules change together; declarations on `native(@..)` and on `@native` never coexist. The implementation
  is in the new pipeline (#2553, #2559).
- **The spec on integration:**
  - `functions/native-functions.md`: rewritten for `@native`, with new rule ids, since the rules change identity;
  - `declarations/aspects/declaration-properties.md`: `implicit` and `auto` removed;
  - `modules.md`: `std::core` as embedded source, and circular imports with RFC-0294;
  - `types/primitives.md`: the primitives declared in std (#2463);
  - a new lang-items page holding the key table of section 4;
  - **an audit, before integrating:** every spec rule that names a std item is listed against the key table, and each
    either has a key or is recorded as resolved by ordinary name lookup (as `List::from` is). It is the converse of
    "every key names a current rule": every current rule that needs a std item names a key (adversarial review,
    2026-12-17, after the callable aspects were found missing);
  - `grammar.pest`: `NativeBinding` removed, regenerating `grammar.md`.
  - `reference/error-codes.md`: `T0038` reworded, since std declares the primitive types; `T0045` is kept
    and retitled "Misused std-only attribute or aspect property", since codes are never reused for another meaning:
    its `implicit`/`auto` case continues as the std-only attribute case, its `declared`-aspect `extend` case and its
    property-written-twice case stay, and the cases of the retired properties are listed as retired; a second use of
    an attribute that is not `@repeatable` (`@inline @inline`) is a new code of its own, since it applies to every
    attribute; `T0038`'s rewording keeps the distinction between a type declaration spelled like a primitive,
    forbidden, and a function or `let` with that spelling, allowed; the intrinsic names reserved for std (stage
    reviews, 2026-12-17).
  - **Std keeps the guarantees the spec states about its types**, which the variant keys do not pin: `Option` and
    `Result` keep `derives Clone(T), Copy(T)` and `derives Clone(T, E), Copy(T, E)`, which the ownership chapter
    guarantees. The migration audit (task #41) checks each such guarantee against std (ninth stage review).
  - The grammar's `AspectProperty` loses only `implicit` and `auto`; `declared` and `derivable` stay. One cutover
    removes the two properties, their `T0045` cases and their fixtures together (fifth stage review).
- **Fixtures** that use `native(@..)` are rewritten against the new rules, not carried over.

*(Adversarial review, 2026-12-16.)*

### 7. In Metel-Core

Lang items and native bindings name things; they change no rule of Metel-Core. Opaque host types are Core types whose
operations are host functions, which Core already has for `native` functions. The signature the host's table is checked
against is the elaborated Core signature, so the check adds no Core construct. No formal sketch is needed.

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
| `@lang_item("copy")`, a string key (this RFC's first revision) | A typo is caught only by a check against the spec's table, and one generic attribute cannot restrict each key's positions. |
| `@lang_item(LangKey::Copy)`, an enum of keys | A name error for typos, but Metel has no short form for a variant, so every use names the enum; positions still cannot be restricted per key. |
| `@native("std.core.println")`, a string key (this RFC until 2026-12-15) | The key repeats the declaration and can be misspelled; sharing one key between impls hides a dispatch the host can do by registration. |
| One attribute per native binding, as for lang items | The native set is the host's and changes with every host function; declaring each copies the host's table into Metel and adds no check that the signature check does not. |
| `native type` as its own declaration form (#2463) | A keyword for one std-only form; an attribute on `type` says the same. |

---

## Interactions

- **RFC-0095.** The attribute syntax, `std::attr` and `T0045` for std-only attributes.
- **RFC-0212** (implemented). Superseded when this RFC is accepted, except `declared` and `derivable` (section 5). Its
  provenance rule and `T0045` carry over.
- **RFC-0206** (implemented). Section 8's rejection of the lang-item form is reopened (see above); section 2 is unchanged.
- **RFC-0284** (implemented). `Deinit` is the `deinit` lang item.
- **RFC-0237, RFC-0238** (drafts). Meta-aspects would later replace `declared` and `derivable`.
- **RFC-0172, #2515.** Kinds and layout of opaque host types.
- **RFC-0244** (implemented). The `copy` keyword's lookup goes to the `copy` lang item.
- **RFC-0294, RFC-0297** (drafts joining this RFC's stage, Lang items and metadata, 2026-12-17). Import cycles allowed,
  evaluation cycles forbidden; std's modules refer to each other (section 1); nothing at module level runs at run time.
- **Arrays.** No key needs a generic array length: arrays keep the spec's structural `Copy` rule until comptime
  (RFC-0132, v0.19.0), when `[T; N]: Copy` can be a std impl (v0.18.0 review, 2026-12-17).
- **#2559.** The migration of `native(@..)`.
- **ADR-0054, ADR-0066, ADR-0067.** Resolution by identity.

---

## Costs

- **A second source of truth for the key set.** The spec defines the keys; std attaches them. A typo in std is an error
  when std is loaded.
- **Std is coupled to the compiler.** Moving a lang item is no longer a free edit. That is already true for the built-ins;
  the attribute makes it visible.
- **Migration.** `core::mtl`'s properties, every `native(@..)`, and the spec's aspect-property and native-function
  chapters change. The implementation is in the new pipeline (#2553, #2559).

---

## Open questions

1. ~~Keys as strings or identifiers.~~ Decided 2026-12-15: one attribute per key in `std::lang` (section 1).
2. **Separate compilation.** Provenance and the lang-item table are carried in compiled artifacts (RFC-0212 open
   question 6). Deferred to the separate-compilation design; it does not block acceptance.
3. ~~User lang items.~~ No: a second std is not a supported configuration, as Rust's `#[lang]` is nightly-only for
   `no_core` crates (language owner, 2026-12-17).

---

## Decision

**Outcome:** accepted, 2026-12-15 (language owner).

- Lang items are std-only attributes, one per key, declared in `std::lang` (`@lang::copy`); the spec defines the key set.
- Native bindings are a bare `@native`, identified by the declaration's path, with Core signatures (stage, static
  parameters, evidence, passing modes) checked against the host, by-value arguments moving into the host, opaque types
  checked against a host descriptor, and native code trusted (revised 2026-12-15 and 2026-12-16; section 6a says when
  each check can be enforced); the `native` keyword and `NativeBinding` are retired (#2559).
- Opaque host types (`@lang::i64 @native pub copy type i64;`) are part of this RFC; they take declaration clauses, so
  the primitives grant `Copy` in their declaration.
- `implicit` and `auto` are removed; `declared` and `derivable` stay until meta-aspects are decided.
- Each RFC that adds a compiler dependency on a std item adds its key.
