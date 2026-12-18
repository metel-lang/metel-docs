---
id: rfc-0299
title: "Private names in public signatures"
date: '2026-12-17'
status: draft
bucket: core
---

> **Draft (2026-12-17).** Raised by the integration review of RFC-0297: `pub let` was briefly given a private-type
> check that `pub fun` does not have, and the check was removed to keep one rule for every public signature. This RFC
> proposes that rule for all of them.

## Summary

A public signature may not name a type or aspect that is less visible than the signature itself. A `pub fun` whose
result is a private struct, a `pub let` whose type is one, a `pub` aspect whose method takes one, or a `pub fun` bounded
by a private aspect is rejected with `T0009` at the name, with a fix-it that makes the named declaration `pub`. So is an
aspect argument or associated-type definition in an implementation of a public aspect, which would hand a private type
to its callers. As a backstop, no expression in another module may have a static type that names a private
declaration (type privacy, as in Rust). Only written
names are checked; values of private types still reach other modules through `-> extends A` and generic
instantiation, where they stay opaque.

```metel
struct Hidden { value: i64 }
aspect Shown { fun show(&self) -> String; }

pub fun make() -> Hidden { Hidden(value = 1) }          // T0009: `Hidden` is private to this module
pub fun shown() -> extends Shown { Hidden(value = 1) }  // T0009: `Shown` is private to this module
pub let NONE: [Hidden; 0] := [];                         // T0009

fun helper() -> Hidden { Hidden(value = 2) }            // fine: `helper` is private
extend Hidden: Shown { fun show(&self) -> String { "h" } }  // fine: an impl header is not a signature
```

---

## Motivation

The spec already rejects a public signature that names a **private field**
([visibility legality-8](../../reference/spec/modules/visibility.md#spec.modules.visibility.legality-8)): "the field's
name would become part of the module's API". A **private type** in the same position is the stronger case, and it is
allowed today. A caller of `pub fun make() -> Hidden` receives a value whose type it cannot write: it cannot annotate a
binding with it, take it as a parameter, put it in a struct of its own or name it in a bound. The module's API has a
type in it that the module did not publish. Rejecting private fields but not private types is a local exception; this
RFC makes the rule general.

Three facts make the strict rule cheap in Metel:

1. **Signatures are written.** Module-level declarations write their signature (RFC-0193), module-level constants write
   their type (RFC-0297), and inferred polymorphism was removed (RFC-0196). A check on the names a signature writes
   catches almost every case at the declaration, where the fix belongs. The remaining routes go through substitution,
   not through a written name, and section 2b closes them at the use.
2. **Tightening later breaks programs; loosening does not.** Before 1.0 the strict rule can be adopted for free, and
   relaxed later if an idiom needs it.
3. **The corpus barely uses the pattern.** A scan of the 2,975 `.mtl` files in metel-core (fixtures, standard library,
   benchmarks) found 10 files, in 6 fixtures and none in the standard library, listed under Migration.

---

## Proposal

### 1. The rule

A **public signature** may not name a type or aspect whose visibility is narrower than the signature's own. Today Metel
has two visibilities, `pub` and module-private, so this reads: a `pub` signature may not name a module-private type,
type alias or aspect. The rule is stated by comparison so that a later visibility level (RFC-0276's packages) needs no
new rule, as C#'s "at least as accessible" rule is.

A violation is `T0009` at the name, naming the private declaration and the signature, with a fix-it that adds `pub` to
the declaration and, where the signature is written with `pub`, a second that removes it. An implementation's aspect
arguments and associated-type definitions have no `pub` of their own, so for them only the first is offered.

A private declaration of **another** module cannot be named at all
([visibility legality-1](../../reference/spec/modules/visibility.md#spec.modules.visibility.legality-1)), so in practice
the rule concerns declarations private to the signature's own module.

**Which names, and when.** The check reads the signature's names as resolved, before any alias is expanded:
`type Local := i64; pub type API := Local;` is rejected, although `API` expands to `i64`. It walks every type and aspect
written in the signature, at any depth: type arguments, callable parameter and result types, `dyn` objects and their
aspect arguments, `-> extends A`, residual anchors, row arguments and `..T`, and positive, negative and equality bounds.
It does not enter **value expressions**: an array length (`pub let BYTES: [u8; WIDTH]` with a private constant `WIDTH`)
and a parameter's default value are values, and only the value takes part in the type. It concerns **type and aspect
names only**: a private field in a residual or an opaque tail stays under visibility legality-8 and legality-5, which
this RFC does not change.

### 2. What is a public signature

| Declaration | Parts checked |
|---|---|
| `pub struct`, `pub enum`, `pub type` alias, `pub aspect` | its generic parameters' bounds and `where` clauses |
| `pub` field of a `pub` struct, and a `pub` named field of a `pub` enum's variant | the field's type |
| `pub fun` | parameters, result (including `-> extends A`), generic parameters' bounds and `where` clauses |
| `pub` inherent method or associated function, with or without a receiver | the same, and the enclosing `extend` header: its target, which gives `Self` its meaning (`extend W<Local> { pub fun again(self) -> Self }` names `Local`), and its bounds and `where` clauses, which decide whether a caller may use it |
| `pub let` | the written type |
| `pub type` alias | the expansion as written |
| `pub aspect` | its methods' signatures, its `requires` super-aspects, its associated types' bounds |
| `pub attribute` (only in `std::lang` until library attributes, RFC-0298) | its receiver, parameters, generic parameters' bounds and `where` clauses, as a `pub fun`'s: `pub attribute must_use<I: MustUseTarget>` requires a public `MustUseTarget` |
| **an implementation of a public aspect**, whatever its target | its aspect arguments (`extend S: Supply<Hidden>`) and its associated-type definitions (`type Item := Hidden;`). The implementation is visible wherever the aspect is: a concrete call (`S().get()`) or a call on an opaque result (`open().get()` with `-> extends Source`) substitutes them into the aspect's public signature, so a client would hold a concrete `Hidden`. They are read **after substitution** (section 2a) |
| `export` of a declaration | nothing new: re-exporting does not change a declaration's visibility, and the declaration's own signature was checked where it is declared |

#### 2a. What an implementation's types mean

An aspect argument or associated-type definition can denote a type without writing its name. Before the check reads
them, two substitutions make every such type written:

- **`Self`** is replaced by the implementation's target. `extend Hidden: Source { type Item := Self; }` names
  `Hidden`, so with `Hidden` private it is `T0009`; without this, `open().get()` on `-> extends Source` would give a
  client a value of static type `Hidden`.
- **A type parameter fixed by an equality bound** is replaced by the projection it equals, which names the bound's
  aspect. In `extend<C, F: Secret<Out = C>> Wrapper<F>: Read { type Item := C; }`, `C` is `F`'s `Out` under `Secret`,
  so with `Secret` private the definition is `T0009`; without this, `Wrapper(inner = Seed()).get()` would give a
  client the `Hidden` that `Seed`'s implementation of `Secret` defines.

A type parameter that no equality bound fixes stays a parameter, chosen by the caller, who names it. A projection
through a public aspect needs no more: that aspect's implementations are checked by the same rule, so whatever they
define is public. The check is therefore by induction over implementations, and still reads only names.

Section 2a gives early errors at the implementation for the routes it recognizes; it does not need to be complete.
Substitution has more routes than it lists: an opaque result's hidden type supplies a generic argument
(`-> extends Source` returning `Box(value = Hidden())` with `type Item := T`), and a bound fixes a parameter through
an aspect argument without an equality (`F: Secret<X>` with `Seed: Secret<Hidden>`). Section 2b closes every such
route.

#### 2b. Type privacy at each use

In a module where a declaration is not visible, **no expression may have a static type that names it**, after
associated types and aspect arguments are resolved and aliases expanded. The same holds for the type of every binding,
pattern and temporary the module's code creates, written or inferred. A violation is `T0009` at the expression,
naming the private declaration and the route that produced the type (the implementation and the substitution).

This is Rust's type privacy (RFC 2145): with it, no private type becomes the static type of anything in another
module's code, by any route, written or substituted, and sections 1 to 2a are the earlier, clearer diagnostic at the
declaration that causes it. Precisely:

- **Static types, as checked.** The check reads the type each expression has in the body check, never the hidden type
  of an opaque result or the concrete types dispatch substitutes. An `-> extends A` result keeps its opaque type
  through generic instantiation (`id(open())`), an inherited `Self` result (`.again()`), a closure's inferred result
  and re-exports. Only resolving an associated type replaces it, which is what makes `open().get()` a `Hidden`.
- **Every subexpression.** An expression that is then coerced (to `dyn Shown`, or to an opaque bound) or bound to `_`
  is checked as it is before the coercion: `let x: dyn Shown := open().get();` is `T0009` at `open().get()`. A public
  type at the end of a chain does not excuse a private intermediate.
- **Opaque row tails are not entered.** A residual's tail that binds a struct's private fields (`R` in
  `Token.{ .tag, R }`) is checked as its anchor and the fields it exposes; what `R` holds is the anchor's business, as
  visibility legality-8 allows forwarding it. So `read(make())` with `read<..R>(t: Token.{ .tag, R })` is legal even
  when a private field of `Token` has a private type.
- **Inferred type arguments may be private.** In `inspect(open())` with `fun inspect<S: Source<Item = T>, T: Code>`,
  `T` is inferred as `Hidden` and `T::code()` selects `Hidden`'s implementation of the public aspect `Code`. No value
  of type `Hidden` is created in the client: inside `inspect`, `T` is a parameter, checked once for every argument. A
  type argument is not a static type of the client's code, so it is permitted, as Rust permits it.

So `open().get()` is `T0009` when `get` resolves to `Hidden`, and fine when it resolves to a public type.

The check reads each expression's type, which the body check computes anyway; it adds no dependency between modules
(RFC-0294), since visibility is known once names are resolved.

Not checked by sections 1 to 2a (section 2b still checks every expression of another module's code):

- **Private declarations**, whatever they name.
- **Aspect implementation methods.** Their signature is the aspect's, with each associated type replaced by its
  definition, and both are checked: the aspect at the aspect, the definitions by the row above.
- **The rest of an implementation header**: its target and its bounds. `extend Hidden: Shown`, and a declaration grant
  `pub struct Token: Key` of a private aspect, declare an implementation, not an API. A private target is reached only
  through values that arrive opaque (section 3), and an implementation of a private aspect cannot be called or bounded
  by another module. Other modules cannot name `Key`, so they can neither call through it
  nor bound by it. The grant can still be observed: if a public aspect has a conditional implementation
  `extend<T: Key> T: Pub`, whether `Token: Pub` holds depends on it. That effect is permitted; the rule is about
  names a client must write, not about what an implementation decides. Rust allows `impl PrivateTrait for PubType` in
  the same way.
- **Bodies and local declarations**, and any type that is only inferred inside a body.
- **`std::lang`'s compiler-owned declarations** get no exemption: the attributes are `pub` (`std::attr` re-exports
  them) and their receiver groups (`MustUseTarget`) are declared `pub` there, so they satisfy the rule as written.

### 3. Values of private types still travel

The rule is about names, not values. A value of a private type still reaches another module as the result of
`pub fun f() -> extends A` (with `A` public), or as a generic argument a function of another module is instantiated
with. It arrives opaque: through `-> extends A` only `A`'s methods apply, and through a generic parameter only the
parameter's bounds, so a row bound reads the struct's `pub` fields
([visibility legality-5](../../reference/spec/modules/visibility.md#spec.modules.visibility.legality-5)) and nothing
else.

[Visibility legality-1](../../reference/spec/modules/visibility.md#spec.modules.visibility.legality-1) says a `pub`
field of a private struct is unreachable across a module boundary "regardless of how a value of that struct's type was
obtained", with the example of a `pub` function that returns the struct. Under this RFC that function is an error, and
no route gives another module's code a value whose static type is the private struct: section 2b rejects any
expression of that type, whatever produced it. Direct field access therefore cannot be written. The sentence stays, as the statement of what visibility means; its example becomes this RFC's rule.

### 4. Every module, imported or not

The check applies to every module, including the root module and one that no module imports. Whether a module is
imported is a property of the program, not of the module, and with cyclic imports (RFC-0294) a module's checks must not
depend on who reads it. Rust and C# check every module the same way.

---

## Other languages

| Language | A private type in a public signature |
|---|---|
| C# | Error, CS0050 to CS0059 ("inconsistent accessibility"): a member's types must be at least as accessible as the member. |
| Swift | Error: "function cannot be declared public because its result uses an internal type". |
| Kotlin | Error: `EXPOSED_FUNCTION_RETURN_TYPE`, `EXPOSED_PARAMETER_TYPE` and related diagnostics. |
| Rust | RFC 136 (2014) made private types in public signatures an error (`E0446`) or the `private_in_public` lint. RFC 2145 (2017) added *type privacy*, a check at each use that no private type is reached, and argued that with it the declaration-side check could be relaxed. Rust 1.74 (2023) did so: `private_in_public` became the warn-by-default lints `private_interfaces` and `private_bounds`. `E0446` still rejects a private type in an associated-type definition of a public trait's impl. |
| Java | Allowed: a public method may return a package-private class, and callers hold values they cannot name. |
| Go | Allowed: an exported constructor may return an unexported type; linters (`revive`'s `unexported-return`) flag it. |
| Haskell | Allowed: an exported function may mention a type the module does not export. |

Rust relaxed its declaration-side rule because it had a second line of defence, type privacy at every use, and
because the declaration-side rule was imprecise where types were inferred (`impl Trait`, closures). This RFC keeps
both: type privacy at each use (section 2b) is the guarantee, and the declaration-side rule, which is precise in
Metel because module-level signatures are written (Motivation, point 1), reports the cause where it is written. Rust
kept one declaration-side error, for associated-type definitions, and this RFC checks those too (section 2). The other
reason Rust gave:
- **Sealed traits.** A public trait with a private supertrait cannot be implemented outside its crate, and the strict
  rule forbade that trick. Metel has no sealing idiom today; if it needs one, it should get its own spelling rather than
  a visibility side effect (Open question 1).

---

## Alternatives considered

- **No rule** (Java, Go, Haskell). Leaves APIs with unnameable types, and keeps legality-8 an exception for fields.
- **A warning** (Rust today). A warning is not part of the language's meaning, and a lint that most code is expected to
  silence does not decide what an API is. A warning could later be offered if the error proves too strict.
- **Only the declaration-side rule.** An earlier draft relied on written names, then added substitution cases one by
  one (section 2a) as reviews found routes through `Self`, equality bounds, opaque results' generic arguments and
  aspect-argument bounds. Each fix was local. Type privacy at each use (section 2b) is the general rule; the
  declaration-side rule stays for its earlier diagnostic.
- **Only type privacy at each use.** It would be sufficient alone, but the error would appear in the client, far
  from the `pub` signature that caused it. Both are kept, as Rust keeps its associated-type error beside type
  privacy.

---

## Migration

A scan of the 2,975 `.mtl` files in metel-core (fixtures, standard library, benchmarks) found 10 files, in 6
fixtures, with a public signature naming a declaration private to its module. The scan is line-based: it reads
single-line signatures and struct fields, so a multi-line signature could be missed. The standard library's sources
have no hit.

| Fixture | What it writes | Change |
|---|---|---|
| `module_semantics/opaque_return_method_dispatches_by_identity_not_bare_name` (`module1.mtl`, `module2.mtl`) | `pub fun make1() -> extends ShownOne`, with `aspect ShownOne` private | make the aspects `pub`; the fixture tests dispatch, not visibility |
| `module_semantics/same_named_type_different_aspects_same_method_name_no_ambiguity` (`module1.mtl`, `module2.mtl`) | the same pattern | the same |
| `typechecking/cross_module_return_impl_aspect` (`main.mtl`, `module1.mtl`, `module2.mtl`) | `pub fun make_string() -> extends Display`, each module with its own private `aspect Display`, the root module included | the same |
| `module_semantics/public_field_on_private_struct_across_modules_is_t0009` (`token.mtl`) | `pub fun make() -> Secret`, with `struct Secret` private | `make` itself becomes `T0009`, at `token.mtl`; the fixture cites this RFC's rule. Legality-1's field clause has no remaining written route (section 3), so it is covered by its other fixtures, of a private struct's field named directly |
| `typechecking/generics/neg_extraction_includes_a_structs_public_fields` | `pub struct Leaky { pub inner: Opaque }`, with `struct Opaque` private | make `Opaque` `pub`; the fixture tests a field-wise bound (`T0012`), not visibility |
| `typechecking/records/release_matrix_late_public_alias_names_private_field_rejected` | `pub fun peek(t: Ticket) -> Peek`, with `type Peek` private | make `Peek` `pub`, so the fixture keeps testing that an alias spelling a private field does not hide it (legality-8), and a private-alias diagnostic cannot satisfy it in place of the residual-field one |

The cost is concentrated in one idiom: **returning `-> extends A` where `A` is private to the module**, so that callers
in other modules call `A`'s methods on a value whose aspect they cannot name. Three of the six fixtures use it. Under
this RFC the aspect is part of the API and must be `pub`, as Swift requires of the protocol in an opaque `some P`
result.

---

## In Metel-Core

None. The rule is a check on declarations before elaboration; Core has no visibility.

---

## Interactions

- **RFC-0032 (field-level visibility).** Unchanged: a `pub` field of a private struct is part of the struct's row and
  is not reported (visibility legality-5, which superseded RFC-0032 section 8's warning), and a private struct's field
  stays unreachable by name across modules (section 7). This RFC adds the rule for the type itself.
- **Associated types** (spec `associated-types.legality-4` and `-5`). A definition in an implementation of a public
  aspect for a public type is checked (section 2), as Rust's `E0446` does.
- **Bounds on declarations** (spec `aspect-bounds-on-struct-and-enum-type-parameters`). A `pub struct Vault<T> where
  T: Key` makes `Key` part of how `Vault` is constructed, so it is checked (section 2).
- **RFC-0294 (cyclic imports).** The check reads only the declaration and the visibility of the names it resolves to,
  so it adds no dependency between modules' checks.
- **RFC-0297 (module-level declarations).** `pub let` is a public signature, as its section 1 already says; the
  integration note there records that this RFC supplies the private-type half.
- **RFC-0037 (return-position `extends A`).** The aspect in `-> extends A` is part of the signature, so it must be as
  visible as the function.
- **RFC-0276 (packages).** A package visibility level slots into section 1's comparison without a new rule.

---

## What changes in the spec

- `reference/spec/modules/visibility.md`: a second legality rule for section 2b, type privacy at each use.
- `reference/spec/declarations/type-aliases.md`, legality-1: an alias use is still replaced by its expansion, after
  name resolution records which declaration each written name resolves to, so that this RFC's check reads the alias
  itself (section 1). Nothing else about aliases changes.
- `reference/spec/modules/visibility.md`: a new legality rule with section 1's statement and section 2's table; the
  prose before legality-8 introduces it beside the private-field rule; legality-1's example names the `-> extends A`
  route; legality-10's sentence that a constant's type is checked as a function's signature stays and now includes the
  private-type check.
- `reference/spec/error-codes.md`, `T0009`: adds "a public signature names a declaration less visible than itself".
- Fixtures: the six above; a new negative fixture for each row of section 2's table; a positive fixture for an impl of
  a private aspect for a public type, and one for a private function naming a private type.

---

## Open questions

1. **Sealing.** With this rule, Rust's sealed-trait trick (a public aspect requiring a private one) is unavailable.
   Does Metel need sealed aspects, and if so with which spelling? This RFC does not add one.
2. **Type aliases with private fields.** Visibility legality-5 makes a `pub` alias whose expansion names a private field
   a warning, while legality-8 makes the same field in a `pub fun` signature an error. Should the alias case become the
   error too, so that every public signature follows one rule for fields as this RFC does for types?

---

## Decision

**Outcome:** *(pending)*
