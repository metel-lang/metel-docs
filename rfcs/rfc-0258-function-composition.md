---
id: rfc-0258
title: "Function Composition"
date: '2026-11-27'
status: integrated
updated: '2026-12-14'
tracking: 'https://github.com/metel-lang/metel-core/issues/2269'
bucket: addition
coverage:
  "1": { spec: "spec.expressions.composition.legality-1" }
  "2": { spec: "spec.expressions.composition.legality-4" }
  "3": { spec: "spec.expressions.composition.legality-5" }
  "4": { spec: "spec.expressions.composition.legality-2" }
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2409'
impl_status: in-progress
---

> **Status — under review (2026-12-02).** Scheduled for v0.17.0 design settlement.
>
> **Narrowed (2026-12-03).** The language owner narrowed this RFC to the `>->` operator, with `?` on a stage for
> fallible functions, defined as one closure. It may depend on other v0.17.0 RFCs. The `then` method, composition over
> user-defined `Try` types and tuple spreading moved to RFC-0271.
>
> **Planned with its implementation (2026-12-04)**, in the Pipelines stage (metel-core#2346).
>
> **Design completed (2026-12-07).** The lowering is stated without a block expression, which the language does not
> have (section 1). Arity, defaults, moved operands, diagnostics, the grammar rule and the bounded-callable case are
> specified (sections 1, 3 and 4). Every dependency has landed: RFC-0262 and the defects it needed (metel-core#2293,
> #2389, #2394). What was checked is re-run on the current develop.

> **Status — accepted (2026-12-07).** Design complete, every dependency landed, no open question

> **Status — integrated (2026-12-07).** Spec written in reference/spec/expressions/composition.md

> **Exit moved (2026-12-14).** Operands typed by a callable bound (legality-3 and legality-5, metel-core#2507) are
> implemented. What is left is a chain inside a generic body whose first operand's parameter types are not written,
> which is `T0002` (metel-core#2409); closures legality-26 is interim (metel-core#2513), so its fix is the removal of that limit (metel-core#2528).

## Summary

`f >-> g` builds a function that calls `f` and passes its result to `g`. A `?` after a stage unwraps that stage's result
before passing it on, as in a pipeline. A chain means exactly one closure literal, so it has no typing rules of its own.
Nothing here is implemented.

## Motivation

A pipeline evaluates a chain for one input. A composition builds a function that can be stored, passed, or applied to
many inputs:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
let normalize := trim >-> to_lower >-> collapse_spaces;
let validate := parse_age? >-> check_adult? >-> to_group;
```

A closure already expresses both. The operator gives the ordered calls a short spelling that matches `|>`.

## 1. A chain is one closure

An unparenthesized chain of `>->` is one expression, whatever its length. It means one closure literal whose captures
are fresh names initialized by the operands, left to right:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
f1 >-> f2? >-> f3

// means, with the named capture initializers of RFC-0273 as notation
[a = f1, b = f2, c = f3] |p| { c(b(a(p))?) }
```

The notation is not surface syntax today. It is written this way because the two obvious spellings do not work: the
language has no block expression, so a chain cannot be `{ let a := f1; ...; closure }`, and a named function is not a
local, so it cannot appear in a capture list (`[f]` for a `fun f` is rejected). The compiler lowers a chain to the same
form in place, with names no program can write. RFC-0273 would let a program write it.

- The operands are evaluated once each, left to right, when the chain is evaluated, before the closure exists. In
  `reader >-> make_parser()` the call to `make_parser` happens when the chain is built, not when it is applied.
- The closure takes the operand values by value under the ordinary capture rules, so a non-`Copy` operand, such as a
  closure that holds a `String`, is moved into the chain and using it afterwards is `T0019`. A named function value is
  `Copy`. A hidden capture is mutable where calling it needs that.
- Its parameters are all the parameters of the first operand's function type, passed on unchanged. A function value
  takes every parameter positionally: a default (RFC-0248) is not applied through a value, and a keyword argument is
  `T0041`, so a chain over `fun greet(name: String, punct: String := "!")` takes two. For an operand whose type is a
  type parameter, the arity is that of its callable bound (RFC-0161). It must be known where the chain is checked;
  otherwise the result is `T0002`.
- Every later operand takes one parameter, the result of the stage before it. A tuple result is not spread into
  several parameters (RFC-0271), and a stage that returns `()` does not feed a stage with no parameters: both are
  `T0004`, as they are in the closure.
- Inference, ownership, borrowing, effects and the result type are those of that closure, and so is every diagnostic
  about the calls, except where it points: it is reported at the operand of the stage concerned, which the message
  names by position (`stage 2 of the chain`), not at a closure the program does not contain. An expected type supplies
  parameter and result types as it would for a written closure.

The compiler reads one thing from the first operand's type: how many parameters it has.

Grouping does not change a chain without `?`. With `?` it does, because a parenthesized chain is a closure of its own.

## 2. Fallible stages

A trailing `?` on an unparenthesized operand applies to the result of that stage's call, not to the operand. This is the
reading RFC-0204 gives a `?` on a pipeline stage. Only the last `?` of an operand is the stage's: in `load()?? >-> f`
the first belongs to the operand, as it does anywhere. To obtain a function from a fallible expression, parenthesize
it: `(load_step()?) >-> f3`.

- `?` returns from the chain's closure, under the rules of `spec.functions.error-propagation`. Errors convert through
  `From`. The stages after a failure are not called.
- The chain therefore returns what its last stage returns, and after any `?` that must be a type of the same family:
  `Result` with a convertible error, or `Option`.
- A `?` on the last stage is applied to the closure's own result position. It is accepted only where the closure would
  be, for instance for a nested `Result`.
- A plain last stage after a `?` is an error. Nothing wraps it in `Ok` or `Some`, and a constructor cannot yet be named
  as a function to append. A closure with a written return type expresses that case.

## 3. Capabilities and operands

Whether the result is `once` or `var` is inferred from the closure (RFC-0262): calling a captured `once` function
consumes it, and calling a captured `var` function mutates it. No qualifier rule belongs to the operator. Whether the
result is `Copy` follows the closure rules.

An operand is any value that can be called with the arguments of its stage. Today that is a function value, including a
named function, and a value whose type is a type parameter with a callable bound (`F: CallOnce<(), i64>`). In a
generic function the chain's own type cannot be written, so returning one needs a written function type, and the
capability flow of RFC-0262 applies to it: a chain over a `CallOnce` operand is `once` and cannot be returned as a
reusable function. User types that implement a callable aspect follow with RFC-0161 Phase A (metel-core#2136), where a type
with more than one signature is ambiguous in a call (`T0013`). Linear operands follow the closure rules of RFC-0089 and
RFC-0194; a linear stage that a failed `?` would skip is an error there, not here.

An operand with an open rest parameter (RFC-0247) is an error, because nothing fixes its arity. A written function type
fixes it, as in `let f: fun(String, i64): () := log;`, and `f` is then an ordinary operand (decided 2026-12-04). The rule
can be relaxed later without breaking programs.

The result is a function value: calls on it are positional, and it is not generic even when an operand is (RFC-0197).

## 4. Grammar

`>->` is a new operator and one token: the longest match is taken, so `a>->b` composes. It associates to the left and
sits between the range and the additive levels, so it binds looser than arithmetic and casts and tighter than `..`,
comparison, `&&`, `||` and `|>`:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```pest
range_expr   = { compose_expr ~ (range_op ~ compose_expr)? }
compose_expr = { add_expr ~ (">->" ~ add_expr)* }
```

No program changes meaning: `>->` adjacent is not a token today, and `x > ->y` was never valid.

A stage `?` is the ordinary postfix `?` at the end of an operand, read by the chain (section 2); it needs no rule of its
own. A chain is applied in a pipeline by parenthesizing it: `x |> (f >-> g)()`. A closure literal operand needs no
parentheses, because its body is braced: `|s: String| { s.trim() } >-> parse`.

### Spelling

The language owner prefers `>->`. It must not take `<<` or `>>`, which bitwise operators are expected to use (RFC-0154,
ADR-0017); it must leave `->` meaning that a type follows; and it must look unlike `|>`, whose precedence is the
opposite. Candidates considered:

| Spelling | Clashes with future shifts | Main cost |
|---|---|---|
| `>->` (**preferred**) | No | Starts with `>`, so it can be skimmed as a comparison. Distinct from `->`, which it does not overload. Forms a pair with `>=>`. |
| `-\|>` | No | One character from `\|>`; needs a `"-" ~ !"\|>"` lookahead against binary minus; UML association with inheritance. |
| `\|>>` | No | Longest-match ordering against `\|>`, `\|\|`, `\|`; extra bar clutter next to closures; looks like a sibling of `\|>` but binds tighter. |
| `->` | No | Overloads the closure return arrow: `\|x: i64\| -> i64 { x } -> double` has two meanings of `->` on one line. |
| `then` (infix keyword) | No | A new contextual keyword, which is the hardest of these to retract once code uses it. |
| `>>` | **Yes** | The conflict above. Parses fine otherwise: the PEG closes generics with a literal `>`, so `List<List<T>>` is unaffected. |
| `>>` plus `>>>` for shifts | Moved | Taxes shifts, which low-level and hashing code uses constantly (RFC-0176), and `>>>` is *unsigned* shift in Java, JavaScript and C#, a silent trap when porting code. |
| `\|>` for both uses | No | `x \|> f()` applies and `f \|> g` composes, distinguished by one pair of parentheses; a missing `()` silently changes meaning. |
| `.>`, `>>>`, `∘` | Varies | Rejected: field-access lookalike, unsigned-shift lookalike, and hard-to-type Unicode respectively. |

A second operator `>=>` for fallible stages was considered and dropped in favour of `?` on a stage: one operator, with the
same marker that pipelines use.

## Depends on

| RFC | For | State |
|---|---|---|
| RFC-0262 (integrated) | `once` and `var` inferred from the closure | Implemented (metel-core#2389, #2394). A chain over a `once` operand is `once`, one over a `var` operand is `var`, and a generic or unresolved capture is judged the same way. |
| RFC-0161 Phase A (integrated, #2136) | user-defined callables as operands | Adds operands when it lands |
| RFC-0089, RFC-0194 | linear operands | Adds operands when they land |
| RFC-0273 (implemented) | a capture initializer: operands that are not names, evaluated once when the chain is built | Implemented (metel-core#2406): an operand that is not a name is lowered as an initializer (RFC-0273 section 4) |

metel-core#2293, a defect that hand-written closures had (calling a captured `once` or `var` function did not require
the qualifier), is fixed.

## What was checked

The closure each form lowers to was run on develop after metel-core#2396, with the operands bound to locals first. The
operator itself does not exist.

- **Arity.** Closures over zero, one and two parameters and a reference parameter work, as does a generic first operand
  (`id`). A later stage that takes two parameters, or none, after one that returns a value or `()` is `T0004`.
- **Capabilities.** A chain over a `once` operand is `once`: calling it twice is `T0019`. A chain over a `var` operand
  keeps its state across calls. A non-`Copy` operand is moved into the chain and using it afterwards is `T0019`.
- **Fallible stages.** A chain with a `?` in the middle works for both outcomes of `Option` and `Result`, with errors
  converted through `From`. A `?` on the last stage of a nested `Option` is accepted. A plain last stage after a `?` is
  `T0001`, as are mixed `Option` and `Result` stages, and errors with no `From` are `T0007`.
- **Function values.** A default is not applied through a value (`T0004` for the missing argument), a keyword argument
  is `T0041`, and a function type that leaves a defaulted parameter out does not accept the function (`T0001`).
- **Lowering.** A block expression does not parse. A named function in a capture list is `T0026` (metel-core#2397,
  fixed): a function is resolved by name and is never a capture item.

## Interactions

- **RFC-0204** (implemented): the same reading of a stage `?`.
- **RFC-0205** (under review): a hole section can be an operand, as in `(pad(_, ..)) >-> send`.
- **RFC-0164** (draft): if a mutating closure with `?` becomes call-once, a chain changes with hand-written closures.
- **RFC-0247** (under review): section 5 states the rule for a variadic operand.
- **RFC-0265** (draft): if a function value ever applies a default, the first operand's arity in section 1 changes with it.
- **RFC-0273** (integrated): its capture initializer is the notation of section 1 and the form the lowering takes for an operand that is not a name; its section 4 states the lowering by operand kind.
- **RFC-0282** (under review): a call through a type parameter is the bounded operand of section 3.
- **RFC-0271** (draft): the `then` method must mean the same closure.

## Alternatives considered

- **A standard-library function the operator calls.** It needs no expansion in the compiler, but functions
  cannot be overloaded, so it would cover plain `fun` operands with one argument only.
- **A method `then`** as the primary form. Its homes need work outside v0.17.0 (RFC-0271).
- **Wrapping a plain last stage** in `Ok` or `Some`. The meaning would depend on whether the stage already returns a
  `Result`. It can be added later.
- **Writing the closure.** Always available.

## Open questions

None.

## Decision

**Design resolutions.** `>->` is one closure literal, with `?` on a stage, lowered in place with names no program can
write. Arity is that of the first operand's function type, passed on unchanged. A plain last stage is not wrapped.
Variadic operands need a written function type.

**Outcome:** Accepted (language owner, 2026-12-07). `>->` as specified in sections 1 to 4, with no open design
question. Implementation is metel-core#2346.
