---
id: rfc-0293
title: "Parameters by Stage and Supply"
date: '2026-12-15'
status: draft
bucket: core
tracking: 'https://github.com/metel-lang/metel-core/issues/2560'
---

## Summary

Metel has no "generic parameter" as a separate concept. Every parameter has two properties, and each has one answer:

1. **Stage**, static or dynamic, follows from the parameter's **sort**. Types, rows, labels, brands and origins are
   static because nothing of them exists at run time. A value of an ordinary type is dynamic unless it is marked
   `comptime`.
2. **Supply**, how a call provides it, is part of the signature: **written** by the caller in `( )`, **inferred** by
   unification in `< >`, or **resolved** from scope (aspect bounds, context parameters).

A **determinacy rule**, checked where a function is declared, decides whether a parameter may be inferred: only if
unification can recover it uniquely from the written parameters' types or the result type. Otherwise it must be written.

```metel
fun first<T>(xs: &List<T>) -> Option<&T> { .. }               // T: inferred, determined by `xs`
fun get<T, ..R>(l: Label, r: .{ .[l]: T, ..R }) -> T { r.[l] } // l: written; a label in an open row is not determined
comptime fun size_of(T: type) -> u64 { .. }                     // T: written; nothing determines it
fun parse<T: FromStr>(s: &str) -> Result<T, ParseError> { .. } // T: inferred from the expected result type

let n := first(&names);
let id := get(.id, user);
let s := @size_of(i64);
let port: Result<u16, _> := parse("8080");
```

`< >` means *inferred*, not *generic*; `( )` means *written*, not *run-time*. So a label, a type or a number is written
where the caller must name it and inferred where the compiler can find it, and the rule, not the author's taste, says
which. Metel-Core has one function form whose parameters carry a stage; inferred and resolved parameters are filled in
by elaboration.

This supersedes the equivalence of RFC-0132 section 3.6d, under which a static parameter could be written in either
place, and settles how the label RFCs (RFC-0175) and reflection (RFC-0092) spell their parameters. All syntax is
illustrative. Nothing here is accepted or implemented.

---

## Motivation

### Two places for one parameter

RFC-0132 section 3.6d lets a `comptime` parameter appear among the function's parameters as sugar for a generic
parameter, and declares the two spellings equivalent:

```metel
fun get<T, ..R>(comptime l: Label, r: .{ .[l]: T, R }) -> T { r.[l] }

get::<i64, _>(.name, user)          // the label as an argument
get::<.name, i64, _>(user)          // the same function, the label in the generic list
```

RFC-0175 inherits the choice ("the binder `comptime l: Label`, in the generic list or as a parameter"), and RFC-0092
reads `fun first<T>(arr)` as `fun first(comptime T: type, arr)`. Each proposal that adds a compile-time parameter
(labels, reflection targets, array sizes) has had to argue where it belongs, and the arguments did not converge: a label
"is a value" and "is part of the type" at once. Two spellings for one thing leave every API to choose, and a choice made
by taste is made differently each time.

### Where the parameter is written was standing in for two questions

The generic list was being used to say two things: *this parameter is a compile-time thing*, and *the caller does not
write it*. They are independent. `size_of` takes a compile-time type that the caller must write; `first` takes a
compile-time type the caller never writes; an aspect bound is supplied without being written but its evidence (the
implementation) is a run-time value. Separating the two questions leaves nothing to choose.

### Three mechanisms supply parameters without the caller writing them

Unification fills type parameters; impl resolution fills aspect bounds; RFC-0113's context parameters are filled from
scope by type; and RFC-0290 section 8 observes that an effect capability is a parameter passed the same way. A model of
parameters should cover all of them once.

### The kernel wants one function form

The formal model (RFC-0241) is simpler with one function form whose parameters have a stage than with separate type
abstraction, label abstraction, comptime parameters and dictionary passing. Lean, Agda and Idris elaborate their surface
this way.

---

> **Note (2026-12-28, language owner).** RFC-0311 (Compile-Time Values and Parameters) states this RFC's rule for value
> parameters of types that exist at both stages and leaves the rest here. Two things are this RFC's to state:
> - **Types that exist only at compile time** (`Label`, `std::meta`'s kinds), and where their values may go. A review
>   of RFC-0311 found the cases to cover: a value of such a type inside a run-time type (`(Label, i64)`); a type
>   parameter of a run-time function instantiated with one (`id(.name)` through `fun id<T>(x: T) -> T`); an
>   operation whose result is a run-time type (`l == .name` folding to a `boolean`); and such a value as a type's
>   erased argument (`Tag<.name>`).
> - **A redundant `comptime`** on a parameter whose type exists only at compile time (`comptime l: Label`) is an
>   error with a fix-it that removes it, decided by the owner on 2026-12-28 (a warning was considered).

## Proposal

### 1. Stage follows from the sort

| Sort | Stage | Example |
|---|---|---|
| `type` | static | `T`, `size_of(T: type)` |
| row | static | `..R` |
| `Label` | static (RFC-0175: `Label` is compile-time only) | `l: Label` |
| brand | static | `'b` |
| origin | static | `'a`, usually elided |
| effect row | static | `..E` (RFC-0245) |
| a value of a type that exists at both stages (`u64`, `boolean`, an enum) | dynamic, or static when marked `comptime` | `comptime n: u64` |
| any other value | dynamic | `x: String` |

`comptime` is needed only where the type allows both stages. `comptime l: Label` becomes `l: Label`; the marker would
say nothing.

A static parameter never appears in a run-time value except through what it determines (the size of `[T; n]`, the field
`r.[l]` selects). Static parameters are erased after instantiation; whether Core instantiates them or passes them
(RFC-0241 open question 25) is not decided here.

### 2. Supply is part of the signature

```text
fun name < inferred parameters > ( written parameters ) -> Result where resolved parameters
```

| Supply | Where | Who provides it | Stages |
|---|---|---|---|
| **written** | `( )` | the caller, positionally or by name | static or dynamic |
| **inferred** | `< >` | unification at the call, from the written arguments and the expected result type | static only |
| **resolved** | bounds (`T: Display`, `where ..`) and `context` parameters (RFC-0113) | lookup by type: impls for bounds, the scope for context parameters | dynamic in a run-time function (evidence, context values); static in a comptime function, whose whole call runs at compile time |

- **Each parameter has exactly one supply.** There is no second spelling.
- **Written static parameters** sit among the other written parameters, in any order the author chooses, and are passed
  like them: `get(.id, user)`, `@size_of(i64)`, `first_n(3, xs)`. A static argument must be known at compile time
  (RFC-0132 section 1.1); passing a run-time value is an error that names the parameter.
- **Inferred parameters can still be given by hand** when the context does not fix them: `parse::<u16>("8080")`, or by
  name, `parse::<T = u16>("8080")` (open question 1).
- **Dynamic parameters are never inferred by unification.** A run-time value that the caller does not write is a context
  parameter, resolved from scope, or a default (RFC-0248).

### 3. The determinacy rule

A parameter may be inferred only if it is **determined**: unification of the written parameters' types with the
arguments' types, and of the result type with the expected type, recovers it uniquely. The check is made where the
function is declared. A parameter in `< >` that is not determined is an error there, not at a call:

```text
error[T00xx]: `T` cannot be inferred: it does not appear in a parameter's type or the result type
  --> size.mtl:1:22
  |
1 | comptime fun size_of<T>() -> u64
  |                      ^ write it as a parameter: `comptime fun size_of(T: type) -> u64`
```

A parameter is determined when it occurs in at least one **determining position**:

| Determining | Not determining |
|---|---|
| an argument of a nominal type (`List<T>`, `Option<T>`), a tuple, an array's element type | only in a bound (`T: Display`) or nowhere |
| behind a reference or pointer (`&T`, `Box<T>`) | an argument of a type computed at comptime (`Unsigned(n)`, RFC-0272) |
| the type of a fixed field of a record or row (`.{ .x: T }`) | a length expression other than a bare parameter (`[T; n + 1]`) |
| a row tail (`..R`) once the fixed fields are matched | a label in an open row (`.{ .[l]: T, ..R }`): several fields could match |
| an array length that is the bare parameter (`[T; n]`) | under an associated-type projection (`T::Item` does not determine `T`) |
| the result type, when the call has an expected type | an argument of an alias that does not use it injectively |
| an associated type of a determined parameter (`T: Iterable<Item = U>` with `T` determined determines `U`) | |

The table is the rule the type checker implements; the spec states it with the inference rules. A parameter determined
only by the result type is inferred when the call has an expected type and otherwise supplied by hand.

Applied to the cases that started this RFC:

| Function | Parameter | Determined? | So it is |
|---|---|---|---|
| `first<T>(xs: &List<T>)` | `T` | yes, argument of `List` | inferred |
| `get(l: Label, r: .{ .[l]: T, ..R })` | `l` | no, a label in an open row | written |
| | `T`, `R` | yes, once `l` is known: the field's type and the row's tail | inferred |
| `size_of(T: type)` | `T` | no, appears nowhere | written |
| `typeinfo(T: type)` | `T` | no | written, and callable only from comptime code |
| `first_n<T>(n: u64, xs: [T; n])` when `n` is static | `n` | yes, a bare array length; but the caller usually writes it | either: written is allowed for a determined parameter (section 4) |
| `concat<T, comptime N, comptime M>(a: [T; N], b: [T; M]) -> [T; N + M]` | `N`, `M` | yes, bare lengths of `a` and `b` | inferred |

### 4. A determined parameter may still be written

The rule forbids inferring what cannot be inferred; it does not forbid writing what could be. An author may put a
determined static parameter among the written ones when callers are meant to state it (a buffer size, a label that the
call site should show). That is an API decision with a visible effect on every call, like choosing a parameter's
position, and it is made once in the signature. There is still only one way to call the function.

### 5. Origins and brands

Origins and brands are static but are never written and never unified with caller-chosen values:

- **Origins** are inferred by the borrow checker, which has its own solver (outlives constraints), not by unification
  against argument types. They are usually elided (RFC-0067, RFC-0159).
- **Brands** come from opening an existential (RFC-0291) and are fresh; a function receives a brand as an inferred
  parameter determined by the branded argument (`fun push<brand 'd>(c: &Cell<'d, T>)`), and no caller writes one.

Both sit in `< >` when named, and the determinacy rule applies to brands as to types.

### 6. Resolved parameters

Aspect bounds and context parameters are one supply mode with two sources:

- **A bound** `T: Display` is a parameter of the function: the evidence that `T` implements `Display`. It is resolved from
  the impls in scope, by coherence (RFC-0060), and is dynamic: Core passes it, or instantiation removes it.
- **A context parameter** (RFC-0113) is resolved from the caller's scope by type. Ambiguity is an error.
- **Effect capabilities** are the third candidate: RFC-0290 section 8 and RFC-0140 section 11 describe a handler as a
  capability passed down the calls. Whether effects join this mode is decided with the effect RFCs.

Neither is ever written at an ordinary call. A context parameter can be supplied explicitly with RFC-0113's form.

### 7. What code may do with a static parameter

| In | Static values (`n: u64`, `l: Label`) | Types, rows, brands, origins |
|---|---|---|
| run-time code, generic or not | read and compare: `if n > 4`, `l == .id` | opaque: no `==`, no reflection; the body is checked once, for every instantiation |
| a `comptime fun` | data | data: compared, reflected on (`typeinfo`), iterated (RFC-0174) |

This is why `typeinfo(T: type)` is callable only from comptime code, and why a written `type` parameter in a run-time
function is still opaque inside it. `size_of` is a comptime function, host-provided (`@native`, RFC-0249) and invoked
`@size_of(T)`; a run-time function that needs a size calls it, and the call is a constant for each instantiation.
*(2026-12-16: `size_of` was an ordinary function here; it is a comptime function, as RFC-0249 declares it.)*

### 8. Functions as values

**A function whose written parameters include a static one, and every comptime function whatever its parameters, is a
value of its own type, but does not pack into a written function type.** A comptime function runs only at compile time
(RFC-0298 section 1), so `let f: fun(): i64 := answer;` for `comptime fun answer() -> i64` is an error suggesting
`|| @answer()`, a run-time closure holding the constant. A named function used as a value has a type of its own, unique to the declaration and with no fields
(RFC-0275 section 3). The type says which function it is, so a call through the value is resolved statically and its
static arguments are checked at that call like any other. Packing into a written function type (`fun(..): R`, an erased
callable, RFC-0232) is what cannot work: an erased call happens at run time, after the static arguments had to be known.

```metel
let r := get;                                   // a reference to `get`, of its own type
let f: fun(Label, User): String := get;         // error: `get` has a static parameter and cannot be packed
let g: fun(User): String := |u| get(.name, u);  // a closure fixes the label, then packs
```

Inferred parameters are instantiated where the function is used, as today. *(Narrowed 2026-12-16 from "not a value until
they are supplied", RFC-0132 section 3.6d rule 6: the restriction only has to cover packing. RFC-0298 section 4 passes
an attribute function by reference to reflection.)*

### 9. In Metel-Core

Core has one function form, `fun(x1: S1, .., xn: Sn) -> R`, where each `Si` carries a stage. Elaboration fills inferred
parameters by unification, resolved parameters by lookup, and leaves written ones as the call gave them. A type
abstraction is a static parameter of sort `type`; a dictionary is a resolved dynamic parameter. The calculus is a
System F with several kinds of static parameter and value parameters restricted as RFC-0272 restricts types (a type
mentions static values only, and their equality is decided by a fixed set of rules), so type checking stays decidable.

Formal model: this RFC changes Core. Under v0.19.0's rule it needs a formal sketch before acceptance (RFC-0241
section 5.7).

### 10. What changes in other RFCs and the spec

| Where | Change |
|---|---|
| RFC-0132 section 3.6d | Superseded: no equivalence between the two places; `comptime` on a `Label` parameter is not needed |
| RFC-0175 | Label parameters follow the determinacy rule; `get` takes its label as a written parameter |
| RFC-0092 section 1 | `fun first<T>(arr)` is an inferred static parameter, not `fun first(comptime T: type, arr)`; `typeinfo(T)` takes a written one |
| RFC-0113 | Context parameters are the scope-resolved half of the resolved mode |
| RFC-0272 | Computed types are non-determining positions |
| spec, `types/generics` and `functions/declarations` | `< >` is the inferred list; the determinacy rule and its error code |
| std | Any generic parameter that is not determined (functions called only with a turbofish) becomes written |

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| **Both places, equivalent** (RFC-0132 section 3.6d) | The question this RFC removes: every API chooses, and proposals argue it each time. |
| **A style guide** ("put it where callers write it") | Leaves the choice to taste and the two spellings in the language. |
| **Everything is a comptime value** (Zig) | Generic bodies are checked per instantiation; types can be compared in run-time code; two systems overlap. |
| **Free implicit marking** (Lean's `{}`, Agda) | Close to this proposal, but an undeterminable implicit is an error only at a call that cannot solve it. The determinacy check moves the error to the declaration. |
| **Ambiguous type variables allowed** (Haskell's `AllowAmbiguousTypes` with `@T` applications) | The opposite choice: any parameter may be undetermined and supplied with a type application. It makes `size_of @Int` work but brings back two ways to pass one thing. |
| **A separate list for compile-time parameters** (Mojo's `[ ]` parameters, C++ templates) | Splits by stage, which is exactly what made "is a label a parameter or a generic?" a question. |

---

## Prior art

- **Agda, Lean 4, Idris 2**: implicit `{x}`, instance `[x]` and auto-implicit arguments, elaborated into explicit ones.
- **Scala 3**: `using` parameters and `given` instances, resolved from scope.
- **Rust**: E0207 ("the type parameter is not constrained") is the determinacy rule for impls only; functions allow
  undetermined parameters and require a turbofish.
- **Haskell**: injectivity annotations and functional dependencies, the cases where determinacy needs declarations.
- **Zig**: `comptime T: type` written parameters; no inference of types from results.
- **Mojo**: a compile-time parameter list separate from arguments.

---

## Interactions

- **RFC-0132.** Comptime values and the binder; section 3.6d superseded.
- **RFC-0175, RFC-0221, RFC-0174.** Labels as static values; iteration over a row's fields.
- **RFC-0092, RFC-0094.** Reflection takes written `type` parameters, from comptime code only.
- **RFC-0272.** Computed types; non-determining positions.
- **RFC-0113.** Context parameters as resolved parameters.
- **RFC-0060.** Coherence resolves bound evidence.
- **RFC-0245, RFC-0140, RFC-0290.** Effect rows are static parameters; effect capabilities may join the resolved mode.
- **RFC-0159, RFC-0067, RFC-0291.** Origins and brands (section 5).
- **RFC-0248, RFC-0247.** Defaults and variadics apply to written parameters, static or dynamic.
- **RFC-0241.** One function form in Core; formal sketch needed.
- **RFC-0275, RFC-0232.** A named function has a type of its own; section 8 bans only packing into a written function
  type.
- **RFC-0095.** Attribute lookup passes an attribute function by reference (`field.@get(display::rename)`).

---

## Open questions

1. **Supplying an inferred parameter by hand.** Positional turbofish (`parse::<u16>`), named (`parse::<T = u16>`), or both.
   Named survives adding or reordering inferred parameters.
2. **Syntax of a written type parameter.** `size_of(T: type)` (proposed), or `size_of(type T)`.
3. **Determinacy through aliases.** Whether a type alias is transparent for the rule (it is expanded first) or must
   declare which parameters it uses injectively.
4. **Migration.** How many std and corpus signatures have an undetermined generic parameter; each becomes written. An
   audit is part of the review.
5. **Written static parameters and partial application.** Whether `get(.name, _)` produces a function value directly,
   instead of a closure.
6. **Effect capabilities as resolved parameters**, decided with the effect RFCs.
8. **The stage of an attribute's parameters.** The sort table calls any other value dynamic (`x: String`), while
   RFC-0298 makes every parameter of a comptime function static, and the integrated compiler attributes take compiler
   data (`@deprecated("old")`'s `note: String`). State that "dynamic" is about run-time function signatures, and how
   stage and supply take part in the native-signature comparison (RFC-0249, `native-bindings.legality-3`).
   *(Integration cross-check of RFC-0095 and RFC-0249, 2026-12-17.)*
7. ~~Type arguments in parentheses~~ (`typeinfo(fun(i64): i64)`, `@size_of(Box<i64>)`), for every call. Decided
   (language owner, 2026-12-17; recorded as the direction in the RFC-0095 review): C++'s rule for template arguments. An argument that parses as both a type and
   an expression is one node, resolved by the parameter's sort after name resolution; a form that parses only as a type
   (`fun(i64): i64`, `dyn A`, `once fun(..)`) is a type. `&T` and `&var T` parse both ways (a borrow of a value `T`) and
   are resolved by the sort, so `take_ref(&T)` stays a borrow; a fixture keeps it (adversarial review, 2026-12-17). No new syntax, unlike Rust's turbofish-only types or a `type` prefix.

---

## Decision

**Outcome:** *(pending)*
