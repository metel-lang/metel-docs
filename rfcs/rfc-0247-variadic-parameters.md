---
id: rfc-0247
title: "Variadic parameters"
date: '2026-11-23'
status: under-review
updated: '2026-12-07'
tracking: 'https://github.com/metel-lang/metel-core/issues/2173'
bucket: addition
---

> **Status — under review (2026-11-23).** Taken to review as part of the metel-core v0.17.0 plan (#2173)

> **Review — 2026-12-07.** Prepared for acceptance. The design is unchanged; what changed is that it now states what it
> had left to its neighbours: the rest parameter's default (RFC-0248 section 5 already uses it), what a keyword argument
> named like the rest does, where a rest parameter may be declared, the rule for `>->` operands that RFC-0258 points here
> for, aspect methods and `dyn`, and the invariant RFC-0256 asks of it. Stale references were corrected (RFC-0208 is
> integrated and RFC-0248 implemented; RFC-0246, RFC-0255, RFC-0256, RFC-0174 and RFC-0125 are drafts). One error code
> is allocated (`T0050`).

## Summary

A parameter list may end in a **rest parameter**, `..rest: .{ R }`, that receives the extra positional arguments of a call as one
row. Metel has no variadic function today (RFC-0125 says so in its Motivation), and a call's argument list is already a row
(RFC-0151, RFC-0223), so a rest parameter is that row's tail given a name:

```metel
fun log<..R>(level: String, ..rest: .{ R }) where R: Display { /* rest is a tuple */ }

log("info");                      // R = .{}            rest = ()
log("info", 1, "two", 3.5);       // R = .{ .0: i64, .1: String, .2: f64 }   rest = (1, "two", 3.5)

fun log_with_sep<..R>(level: String, ..rest: .{ R }, sep: String) where R: Display { /* ... */ }

log_with_sep("warn", 7, sep = "; "); // only 7 goes into the rest
```

Inside the body `rest` is an ordinary tuple, with labels numbered from `.0` for that value. The call packs the extra positional arguments
into it, once, left to right. The function's arity is a property of the call, not of the declaration, and each call instantiates `R`.

It does not decide how to write operations that recurse over a row's positions (RFC-0125), and it adds no variadic function
*type*: a variadic function used as a value is instantiated at the callable type it is used at (section 4).

---

## Motivation

1. **Direct calls can pass a variable number of extra positionals.** A logging or aggregation
   function can receive a tuple while callers write `log("info", x, y)` or `max(a, b, c)`.
2. **The ordinary binder can separate fixed positionals from a tuple.** RFC-0246 (draft) proposes a deriver
   signature that needs exactly that rule. Its target-dependent flow type and computed default need their own design, so this
   RFC stands on ordinary calls and does not depend on it.

Note what a rest parameter does *not* give. Everything here is already expressible with an explicit row-typed parameter,
`fun log<..R>(level: String, rest: .{ R })`, called as `log("info", (x, y))`; that form checks today. The feature is the call-site
spelling and the instantiation of `R` per call. That is a smaller claim than "variadics", and the Alternatives table weighs it
against doing nothing.

---

## Proposal

### 1. Declaration

```
param_list   = { positional_param* ~ rest_param? ~ keyword_only_param* }
rest_param   = { ".." ~ ident ~ ":" ~ row_type ~ (":=" ~ expr)? }   // row_type is `.{ R }` or a closed tuple type
```

1. **Where.** A rest parameter may be declared by a free function, an associated function, a method (after the receiver) and an
   aspect method. A closure, a function type and a `native` function have none (`T0050`).
2. **Position.** At most one, after every positional parameter (`T0050` otherwise). Parameters after it are **keyword-only**: they
   bind by name (RFC-0223), because a positional argument after a variable number of extras has no place to land. A
   keyword-only parameter may declare a default (RFC-0248).
3. **Type.** The rest parameter's type is exactly one of:
   - the **open** row `.{ R }`, where `R` is bound by a row binder `<..R>` (RFC-0208, integrated), or
   - a **closed** tuple type with consecutive numeric labels starting at `.0`, such as `.{ .0: i64, .1: i64 }`, which groups a
     fixed number of positional arguments into one local.

   Anything else is `T0050`. In particular a row that mixes fixed and open positions, `.{ .0: i64, R }`, is rejected: the
   rest of such a row would need its labels renumbered, which is RFC-0125's open problem.
4. **Bounds.** `where R: Display` means every extra argument is `Display` (RFC-0208 rule 3). A structural bound
   `R: .{ .0: i64, .. }` requires at least that prefix, and is how a body establishes that `rest.0` exists.
5. **Default.** A closed rest may declare a default, `..point: .{ .0: i64, .1: i64 } := (1, 2)` (RFC-0248 section 5). An open
   rest may not (`T0050`): its type is inferred per call, so a default would pin it.
6. **Explicit row arguments.** `R` is inferred from the call. Explicit row arguments (`log::<..{ .0: i64 }>(..)`) are outside
   RFC-0208's shared slice and are rejected, as they are for any row parameter today.

### 2. Calls

A call's arguments split by RFC-0223's rules: positional arguments first, then keyword arguments (`T0040` for a positional
after a keyword). Then, in order:

1. **Fixed positionals.** The positional arguments bind, in order, to the positional parameters that precede the rest. A fixed
   parameter left without an argument needs RFC-0248's final `..` to take its default, and is `T0004` otherwise.
2. **The rest.** **The remaining positional arguments, in order, are packed into the rest parameter** as
   `.{ .0 = x0, .1 = x1, .. }`, with no flattening: a tuple passed as an extra stays one element, `log("info", (x, y))` has
   `R = .{ .0: (X, Y) }`.
   - *Open rest.* `R` is inferred from the types of the extras, each typed with no expected type, as the elements of a tuple
     literal are. With no extras `R` is `.{}`, which is `()` (RFC-0231). An integer literal defaults per call, like any literal.
   - *Closed rest.* Each extra is typed against its position, and the count must match the declared width. A partly filled
     closed rest, or an empty one, is `T0004`, unless a final bare `..` and no explicit extras select the declared default
     (RFC-0248 section 5). Supplying any extras bypasses the default.
3. **Keywords.** A keyword argument binds a named parameter, a fixed one or a keyword-only one. **A keyword naming the rest
   parameter itself binds nothing**: the rest takes positionals only, so `log("info", rest = (1, 2))` is `T0039`, with a message
   that says so. A keyword that binds none is `T0039`, because there is no keyword rest.
4. **Keyword-only parameters** after the rest must each be bound, by a keyword or by a default under RFC-0248's final `..`.
5. **Order.** Arguments evaluate left to right as written (RFC-0223); the rest tuple is formed from the evaluated extras, once.
6. **A fixed parameter cannot be bound by keyword while extras follow it**: positional arguments fill the fixed positionals
   first, so `log(level = "info", 1)` is already `T0040`, and `log("info", 2, level = "x")` binds `level` twice (`T0039`).

### 3. The body

`rest` is an immutable local of tuple type, like any other parameter. It supports ordinary tuple operations under the same shape
and aspect requirements as any other tuple (RFC-0151). Access to `rest.0` requires the row to establish that the position
exists, by a structural bound (section 1 rule 4); an unconstrained `R` can be empty. The rest can be passed to a function
generic over a row. A by-value rest parameter **owns** the packed extras (RFC-0179), so they are the callee's to move, return or
drop. There is no borrowed or mutable rest: extras are packed by value.

The body cannot yet loop over `rest`'s elements one by one. Per-element code needs RFC-0174's `comptime for` over a row (draft),
or a call to a function that is itself generic over the row. This RFC adds neither. A variadic function cannot yet forward its
rest to another call as separate arguments: that is call-site expansion, owned by RFC-0256 (section "Not decided here").

### 4. Function values

A variadic declaration can be used as a function value at a known arity supplied by the expected callable type:

```metel
let f: fun(String, i64, String): () := log;   // R = .{ .0: i64, .1: String }
```

The expected positional `Args` row, from a written function type or from the concrete `Args` of a `Callable` bound (RFC-0161), supplies
every fixed positional parameter and fixes `R` from the remaining positions, renumbered from `.0`. The result is an ordinary
function value at that arity. Its calls use ordinary function-value binding (RFC-0223 rule 5), so they supply the full positional
list. A declaration with keyword-only parameters **after the rest** that have no default needs an explicit closure that binds
them by name; RFC-0295's `named` parameters come before the rest and are packed slots, with one slot map for written
function types and callable bounds (adversarial review, 2026-12-17). An absent
expected type, or one whose arity is still unknown, is `T0002` when the value is packed. *(2026-12-17, RFC-0095
review.)* A reference with no expected type is not packed: it keeps the function's own type (RFC-0275 section 3), with
no arity chosen, and each call through it binds as a direct call, so `let g := log; g("x", 1)` is legal. Arity is chosen
only where a written function type or a `Callable` bound needs it, as C# 12 does for `params` through a method group's
natural type. This conversion requires no generic variadic `Callable` impl or
type that quantifies over arity.

### 5. Chains

RFC-0258 section 1 reads a chain's parameters from its first operand's function type, so an operand needs a fixed arity.

- A function with an **open** rest parameter named as an operand is `T0002`, because nothing fixes its arity. A written function
  type fixes it, as in `let f: fun(String, i64): () := log;`, and `f` is then an ordinary operand (decided 2026-12-04, RFC-0258).
  The rule can be relaxed later without breaking programs.
- A function with a **closed** rest has the arity of its fixed positionals plus the rest's width, and is an ordinary operand.
  The chain calls it by name with positional arguments, so a keyword-only parameter without a default is `T0004` at that call.

### 6. Aspects, methods and `dyn`

- An **aspect method** may declare a rest parameter. An impl method must declare the same one: the same name (`T0042`, RFC-0223
  rule 6), the same kind (open or closed), and for a closed rest the same width. The impl's row binder may be named differently.
- A method with an open rest parameter has a row parameter of its own, so it is generic and is excluded from the vtable
  (RFC-0008 rule 2): it cannot be called through `dyn`. A method with a closed rest is an ordinary method for that purpose.
- A rest parameter follows the receiver, which is never a rest and never a keyword argument.

### 7. The collected row is dense

The row a call collects has the labels `.0` to `.n-1`, with no gap, by construction. RFC-0256 asks whether a rest parameter
supplies "density evidence" for generic forwarding. This RFC states the fact and nothing more: wherever `R` is the rest of a call
it is dense. It adds no `Dense` aspect, no row kind and no bound for a body to name; how that fact crosses aliases, equations and
return values is RFC-0256's question.

### 8. Overloads

There are none: overloading of free functions is removed before this RFC is implemented (metel-core#2112, decided
2026-12-04). A variadic function is the only function of its name, so no ranking between candidates is needed.

### Errors

| Code | Meaning | New |
|---|---|---|
| `T0050` | An invalid rest parameter declaration: a second one or one before a positional parameter, a rest type that is not `.{ R }` or a closed numeric tuple, a default on an open rest, or a rest on a closure, function type or `native` function | yes |
| `T0004` | Too few arguments for the fixed positionals, or a closed rest partly filled or empty | no |
| `T0039` | A keyword that binds nothing, including one naming the rest parameter | no |
| `T0040` | A positional argument after a keyword argument | no |
| `T0042` | An impl method's parameters, rest included, differ from the aspect's | no |
| `T0002` | A variadic function used as a value or a chain operand with no known arity | no |

### Scope of the first implementation

The v0.17.0 plan implements variadic parameters for functions and methods **called directly**. Function values (section 4),
aspect methods (section 6) and chain operands (section 5) may answer "not implemented yet" with a clear error until their
turn. The language rules above are the same either way.

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| Do nothing: pass an explicit tuple, `log("info", (x, y))` | It works today. It is the baseline, and the Motivation says what a rest parameter removes. Reasonable to choose if nothing else needs the feature. |
| Homogeneous rest, `..xs: i64` collecting into a sequence of `i64` | Needs a collection with an unknown length, which a row of fixed arity does not. A bound on the row (`where R: Is<i64>`-style) covers the common case without one. Left to a later RFC. |
| A rest that mixes fixed and open positions, `.{ .0: i64, R }` | The rest of that row has the labels `.1, .2, ..`, which is not a tuple: renumbering, which RFC-0125 leaves unbuilt. The closed form groups a fixed prefix without it. |
| `*args` or `...args` spelling | `..` already means "the rest" in row tails, spreads and patterns, and the RFC-0208 binder is `..R`. |
| A keyword rest (`**kwargs`) | A named label that binds no parameter is an error today (`T0039`) and keeping it so catches misspelled keywords. |
| Letting the rest be bound by keyword, `log("info", rest = (1, 2))` | Two spellings of one call, one of which packs and one of which does not, and the explicit tuple already works through an ordinary row parameter. |
| Variadic function types, `fun(A, ..R): Ret` | A function's arity is a call fact, and `Callable<Args, Ret>` already has a row for it. A variadic type adds a third thing that is neither a row nor an aspect. |
| Fold the feature into RFC-0125 | RFC-0125 is about operations that recurse by position (`cons`, `uncons`, `curry`) and proposes building nothing yet. A rest parameter does not need any of them, so it should not wait. |

---

## Interaction with other work

- **RFC-0151** (implemented): tuples are numeric-label rows and a call's arguments are such a row. The packed rest is a tuple, so it needs no
  new value form.
- **RFC-0223** (implemented): the binding rules. This RFC adds one parameter kind to them, keyword-only parameters after it, and
  nothing to keyword arguments except that the rest cannot be named.
- **RFC-0208** (integrated): the row binder `<..R>`, `.{ R }` and field-wise bounds, delivered by the stage "Row visibility and
  named records". The signature uses them as they are.
- **RFC-0179** (implemented): a by-value open-row parameter owns the whole argument, which is the ownership of the rest parameter.
- **RFC-0232, RFC-0161** (integrated): function types and `Callable`. Section 4 interacts with both and decides only the concrete case.
- **RFC-0248** (implemented, except the part below): defaults and the final `..`. Its section 5 (a rest default, section 1 rule 5
  here) is the part blocked on this RFC.
- **RFC-0258** (integrated): chains. Section 5 states the rule for a variadic operand that RFC-0258 refers to.
- **RFC-0262** (integrated): closure capabilities. A rest parameter has no closure form, so nothing changes there.
- **RFC-0125** (draft): positional recursion over rows. Direct calls and conversion at a known arity
  use concrete argument positions. A callable abstraction over unknown arities is deferred; RFC-0125's "build nothing yet" is
  consistent with this RFC, which builds none of its operations.
- **RFC-0256** (draft): call-site expansion, the dual of the rest. Section 7 gives it the density fact it asks for.
- **RFC-0246** (draft): owns any use of the rest mechanism by derivations, including their target-dependent flow type. Ordinary
  rest parameters ship independently.
- **RFC-0174** (draft): iterating the elements of `rest` needs `comptime for` over a row.

---

## Costs

- **Parser and checker.** One parameter kind, the packing of extras at a call, and keyword-only parameters after the rest. The
  `param_list` grammar is shared by `fun_decl`, `aspect_method` and `closure_expr`, so the rest form is accepted by the first two and
  rejected for closures.
- **Places that count a function's parameters.** Code that reads `params.len()` as an arity (the lowering of `>->` for a module
  function, keyword binding, the conversion in section 4) must treat a rest parameter as section 5 says.
- **Per-call instantiation of a row.** `R` is inferred per call. The checker already instantiates row parameters, and the evaluator is
  indifferent to arity, but each variadic function adds instantiations the tree-walker never specialises.
- **A feature expressible without itself.** Because an explicit tuple parameter already works, the justification is readability and
  RFC-0246's need, not new power. If the second does not hold, the first alone is a thin case.
- **Diagnostics.** A wrong call to a variadic function has to say whether the failure is in the fixed positionals, the rest bound or a keyword.

---

## Design resolutions

1. **Surface spelling of the type.** Resolved. `..rest: .{ R }` forms the parameter's tuple type from the row
   bound by `<..R>`, using RFC-0208's ordinary row and type syntax. A rest that mixes fixed and open positions is rejected.
2. **The rest's default.** Resolved. A closed rest may have one, an open rest may not (section 1 rule 5), as RFC-0248 section 5 reads.
3. **Naming the rest by keyword.** Resolved. It binds nothing (`T0039`).
4. **Function values.** Resolved. The expected callable type fixes the arity (section 4).
5. **Chains.** Resolved. An open rest is not an operand without a written function type (section 5), as RFC-0258 decided.
6. **Overloads.** No longer a question: overloading of free functions is removed (2026-12-04, metel-core#2112).
7. **Defaults before the rest.** Settled by RFC-0248 section 5. Explicit arguments fill fixed positions before the rest. Only the
   final bare `..` supplies defaults.
8. **Placement.** The stage Function types owns this RFC. The RFC-0208 binder it needs (metel-core#1789 and #2167) is delivered
   earlier, by the stage "Row visibility and named records" (language owner, 2026-11-28). Direct calls and conversion at a concrete
   callable arity need binding and inferring `<..R>`, materializing `.{ R }`, and field-wise bounds. They do not depend on
   general row-equation inference or RFC-0125's generic positional renumbering.

### Not decided here, and not blocking

These are owned elsewhere or deferred, and acceptance does not wait on them:

- **Homogeneous rest** (`..xs: T`). A future proposal must choose between a homogeneous tuple and a variable-length sequence.
- **Call-site spread** (`f(..t)`) is owned by RFC-0256 (draft). Mixed calls such as `f(a, ..t)` stay outside it; positional
  concatenation remains with RFC-0125 or a follow-up. Rest parameters do not wait for call-site expansion.
- **Derivation flows** are owned by RFC-0246 (draft). A derivation-specific `Flow` contract is outside this RFC.
- **Callable values invocable at several arities** are deferred (section 4).

---

## Decision

**Outcome:** *(pending)*
