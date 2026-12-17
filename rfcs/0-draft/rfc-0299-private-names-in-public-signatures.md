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
by a private aspect is rejected with `T0009` at the name, with a fix-it that makes the named declaration `pub`. Only
written names are checked; values of private types still reach other modules through `-> extends A` and generic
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
   their type (RFC-0297), and inferred polymorphism was removed (RFC-0196). A check on the names a signature writes is
   therefore complete. The difficulty that led Rust to relax its rule, types reaching an API through inference, does
   not arise.
2. **Tightening later breaks programs; loosening does not.** Before 1.0 the strict rule can be adopted for free, and
   relaxed later if an idiom needs it.
3. **The corpus barely uses the pattern.** A scan of the 2,975 `.mtl` files in metel-core (fixtures, standard library,
   benchmarks) found 10 files, in 6 fixtures and none in the standard library, listed under Migration.

---

## Proposal

### 1. The rule

A **public signature** may not name a declaration whose visibility is narrower than the signature's own. Today Metel
has two visibilities, `pub` and module-private, so this reads: a `pub` signature may not name a module-private
declaration. The rule is stated by comparison so that a later visibility level (RFC-0276's packages) needs no new
rule, as C#'s "at least as accessible" rule is.

A violation is `T0009` at the name, naming the private declaration and the signature, with a fix-it that adds `pub` to
the declaration, and a second that removes `pub` from the signature.

A private declaration of **another** module cannot be named at all
([visibility legality-1](../../reference/spec/modules/visibility.md#spec.modules.visibility.legality-1)), so in practice
the rule concerns declarations private to the signature's own module.

### 2. What is a public signature

Every written type, aspect and bound in:

| Declaration | Parts checked |
|---|---|
| `pub fun`, and a `pub` inherent method | parameters, result (including `-> extends A`), generic parameters' bounds and `where` clauses |
| `pub` field of a `pub` struct, and a named field of a `pub` enum's variant that is `pub` | the field's type |
| positional payload of a `pub` enum's variant | each position's type (positions are always exposed, RFC-0032) |
| `pub let` | the written type |
| `pub type` alias | the expansion |
| `pub aspect` | its methods' signatures, its `requires` super-aspects, its associated types' bounds and defaults |
| `export` of a declaration | nothing new: re-exporting does not change a declaration's visibility, and the declaration's own signature was checked where it is declared |

Not checked:

- **Private declarations**, whatever they name.
- **Aspect implementation methods.** Their signature is the aspect's, checked at the aspect, as legality-8 already
  exempts them.
- **Implementation headers.** `extend Hidden: Shown`, and `pub struct S: Shown` granting a private aspect to a public
  type, declare an implementation, not an API: other modules cannot name `Shown`, so they can neither call through it
  nor bound by it. Rust allows `impl PrivateTrait for PubType` in the same way.
- **Bodies and local declarations**, and any type that is only inferred.

### 3. Values of private types still travel

The rule is about names, not values. A value of a private type still reaches another module as the result of
`pub fun f() -> extends A` (with `A` public), or through a generic function instantiated with it inside its module. It
arrives opaque: [visibility legality-1](../../reference/spec/modules/visibility.md#spec.modules.visibility.legality-1)
keeps a `pub` field of a private struct unreachable "regardless of how a value of that struct's type was obtained",
and that rule stays. Its example changes from "returned from a `pub` function that never names the struct type
itself" to the `-> extends A` route, the one that remains legal.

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
| Rust | Error from RFC 136 (2014) until Rust 1.74 (2023), which adopted RFC 2145's type privacy: the hard error became the warn-by-default lints `private_interfaces` and `private_bounds`. |
| Java | Allowed: a public method may return a package-private class, and callers hold values they cannot name. |
| Go | Allowed: an exported constructor may return an unexported type; linters (`revive`'s `unexported-return`) flag it. |
| Haskell | Allowed: an exported function may mention a type the module does not export. |

Rust relaxed its rule for two reasons that do not carry over:

- **Inferred types leaked anyway.** `impl Trait` results, closures and associated types put private types into APIs
  that no signature spelled, so a check on written names was both incomplete and in the way. Metel writes every
  module-level signature (Motivation, point 1).
- **Sealed traits.** A public trait with a private supertrait cannot be implemented outside its crate, and the strict
  rule forbade that trick. Metel has no sealing idiom today; if it needs one, it should get its own spelling rather than
  a visibility side effect (Open question 1).

---

## Alternatives considered

- **No rule** (Java, Go, Haskell). Leaves APIs with unnameable types, and keeps legality-8 an exception for fields.
- **A warning** (Rust today). A warning is not part of the language's meaning, and a lint that most code is expected to
  silence does not decide what an API is. A warning could later be offered if the error proves too strict.
- **Reachability instead of names** (Rust's type privacy, which checks every type a public item can expose, including
  through inference). Equivalent here because every signature is written, and harder to state.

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
| `module_semantics/public_field_on_private_struct_across_modules_is_t0009` (`token.mtl`) | `pub fun make() -> Secret`, with `struct Secret` private | `make` itself becomes `T0009`; the fixture is rewritten to obtain the value through `-> extends A` with a public `A`, so it keeps testing legality-1 |
| `typechecking/generics/neg_extraction_includes_a_structs_public_fields` | `pub struct Leaky { pub inner: Opaque }`, with `struct Opaque` private | make `Opaque` `pub`; the fixture tests a field-wise bound (`T0012`), not visibility |
| `typechecking/records/release_matrix_late_public_alias_names_private_field_rejected` | `pub fun peek(t: Ticket) -> Peek`, with `type Peek` private | none: it already expects `T0009` at that signature, for the private field the alias spells; the private alias is a second reason |

The cost is concentrated in one idiom: **returning `-> extends A` where `A` is private to the module**, so that callers
in other modules call `A`'s methods on a value whose aspect they cannot name. Three of the six fixtures use it. Under
this RFC the aspect is part of the API and must be `pub`, as Swift requires of the protocol in an opaque `some P`
result.

---

## In Metel-Core

None. The rule is a check on declarations before elaboration; Core has no visibility.

---

## Interactions

- **RFC-0032 (field-level visibility).** Unchanged: a `pub` field of a private struct is still a warning (its section 8)
  and still unreachable across modules (section 7). This RFC adds the rule for the type itself.
- **RFC-0294 (cyclic imports).** The check reads only the declaration and the visibility of the names it resolves to,
  so it adds no dependency between modules' checks.
- **RFC-0297 (module-level declarations).** `pub let` is a public signature, as its section 1 already says; the
  integration note there records that this RFC supplies the private-type half.
- **RFC-0037 (return-position `extends A`).** The aspect in `-> extends A` is part of the signature, so it must be as
  visible as the function.
- **RFC-0276 (packages).** A package visibility level slots into section 1's comparison without a new rule.

---

## What changes in the spec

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
