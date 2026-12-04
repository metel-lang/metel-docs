---
id: rfc-0258
title: "Function Composition"
date: '2026-11-27'
status: under-review
updated: '2026-12-04'
tracking: 'https://github.com/metel-lang/metel-core/issues/2269'
bucket: addition
---

> **Status — under review (2026-12-02).** Scheduled for v0.17.0 design settlement.
>
> **Narrowed (2026-12-03).** The language owner narrowed this RFC to the `>->` operator, with `?` on a stage for
> fallible functions, defined as one closure. It may depend on other v0.17.0 RFCs. The `then` method, composition over
> user-defined `Try` types and tuple spreading moved to RFC-0271.
>
> **Planned with its implementation (2026-12-04)**, in the Pipelines stage (metel-core#2346).

## Summary

`f >-> g` builds a function that calls `f` and passes its result to `g`. A `?` after a stage unwraps that stage's result
before passing it on, as in a pipeline. A chain means exactly one closure literal, so it has no typing rules of its own.
Nothing here is accepted or implemented.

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

An unparenthesized chain of `>->` is one expression, whatever its length:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
f1 >-> f2? >-> f3

// means
{
    let a := f1;
    let b := f2;
    let c := f3;
    [a, b, c] |p| { c(b(a(p))?) }
}
```

- The operands are evaluated once each, left to right, when the chain is evaluated. The hidden bindings are not
  nameable. A hidden binding is mutable where calling it needs that.
- The closure captures them by value under the ordinary capture rules.
- Its parameters are those of the first operand, as many as it takes, and are passed on unchanged. The first
  operand's parameter list must be known from its type where the chain is checked; otherwise the result is `T0002`.
- Every later operand takes one parameter, the result of the stage before it. A tuple result is not spread into
  several parameters (RFC-0271).
- Inference, ownership, borrowing, effects, the result type and every diagnostic about the calls are those of that
  closure. An expected type supplies parameter and result types as it would for a written closure.

The compiler reads one thing from the first operand's type: how many parameters it has.

Grouping does not change a chain without `?`. With `?` it does, because a parenthesized chain is a closure of its own.

## 2. Fallible stages

A trailing `?` on an unparenthesized operand applies to the result of that stage's call, not to the operand. This is the
reading RFC-0204 gives a `?` on a pipeline stage. To obtain a function from a fallible expression, parenthesize it:
`(load_step()?) >-> f3`.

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
named function. User types that implement a callable aspect follow with RFC-0161 Phase A (metel-core#2136), where a type
with more than one signature is ambiguous in a call (`T0013`). Linear operands follow the closure rules of RFC-0089 and
RFC-0194; a linear stage that a failed `?` would skip is an error there, not here.

An operand with an open rest parameter (RFC-0247) is an error, because nothing fixes its arity. A written function type
fixes it, as in `let f: fun(String, i64): () := log;`, and `f` is then an ordinary operand (decided 2026-12-04). The rule
can be relaxed later without breaking programs.

The result is a function value: calls on it are positional, and it is not generic even when an operand is (RFC-0197).

## 4. Grammar

`>->` is a new operator. It associates to the left, binds looser than arithmetic and tighter than comparison, and so
needs parentheses to be applied in a pipeline: `x |> (f >-> g)()`. A closure literal used as an operand is
parenthesized.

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

| RFC | For | Needed |
|---|---|---|
| RFC-0262 (under review, #2259) | `once` and `var` inferred from the closure | before this can be implemented as written |
| RFC-0161 Phase A (integrated, #2136) | user-defined callables as operands | adds operands when it lands |
| RFC-0089, RFC-0194 | linear operands | adds operands when they land |

metel-core#2293 is a defect that hand-written closures have today: calling a captured `once` or `var` function does not
require the qualifier. The inferred capability of a chain is only right once that is fixed.

## What was checked

Hand-written closures of the forms above were run on develop `946a89731`; the operator itself does not exist. Closures
over one, two and zero parameters worked, as did a `var` closure keeping its state and a qualified `once` closure that
could not be called twice. A chain with a `?` in the middle worked for both outcomes of `Result`. A plain last stage was
rejected (`T0001`), as were mixed `Option` and `Result` stages (`T0001`) and errors with no `From` (`T0007`).

## Interactions

- **RFC-0204** (implemented): the same reading of a stage `?`.
- **RFC-0205** (under review): a hole section can be an operand, as in `(pad(_, ..)) >-> send`.
- **RFC-0164** (draft): if a mutating closure with `?` becomes call-once, a chain changes with hand-written closures.
- **RFC-0247** (under review): section 3 states the rule for a variadic operand.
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

**Outcome:** *(pending)*
