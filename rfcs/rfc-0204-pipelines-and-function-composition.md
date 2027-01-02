---
id: rfc-0204
title: "Pipelines"
date: '2026-11-01'
status: implemented
updated: '2026-12-02'
tracking: 'https://github.com/metel-lang/metel-core/issues/1754'
coverage:
  "1": { spec: "spec.expressions.pipelines.legality-2" }
  "2": { spec: "spec.expressions.pipelines.dynamics-1" }
  "3": { spec: "spec.expressions.pipelines.dynamics-2" }
  "4": { spec: "spec.expressions.pipelines.legality-1" }
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2265'
impl_status: implemented
---

> **Status — accepted (2026-12-02).** Settled stage forms, written-order evaluation, and postfix propagation. Verified the grammar and stage shapes with a Pest prototype.

> **Status — integrated (2026-12-02).** Specified stage syntax, argument binding, written-order evaluation, and propagation with worked interaction examples.

> **Status — implemented (2026-12-02).** The parser, type checker, move checker, and evaluator implement pipeline stages. Spec-anchored fixtures cover all four rules.

## Summary

The pipeline operator inserts its left operand as the first positional argument of
a written call. `x |> f(a)` binds arguments like `f(x, a)`. Each stage evaluates its
input before its callee or method receiver and its written arguments. A trailing `?`
propagates failure from that stage before a later stage starts.

Reusable function composition, including `.then`, fallible composition, and possible
symbolic operators, moved to RFC-0258.

## Motivation

A sequence of free-function calls can be easier to read in execution order:

```metel
let name := collapse_spaces(to_lower(trim(raw)));
let name := raw |> trim() |> to_lower() |> collapse_spaces();
```

## Design

```metel
xs |> filter(is_odd) |> map(times_ten) |> fold(0, add)
```

### 1. Stage forms and argument binding

A stage consists of a written call with parentheses, optionally followed by
postfix `?`. The pipe inserts its input as the first positional argument, after
any receiver. The outermost call in the stage receives the input. For example,
`x |> make_sink().write()` supplies `x` to `write`.

- A path can name a function, an associated function, or a callable value,
  including a local binding. `x |> callback()` binds as `callback(x)`.
  Explicit generic arguments retain their ordinary meaning, as in
  `x |> parse::<i64>()`.
- A path that resolves to a constructor follows the ordinary construction rules.
  `x |> Point(y = 0)` binds as `Point(x, y = 0)`, subject to ordinary field
  binding and visibility checks.
- A written method call uses its written receiver. `x |> log.write()` binds as
  `log.write(x)`. The pipe supplies no implicit receiver for `x |> write()`.
- A bare callee (`x |> f`), a parenthesized callee (`x |> (f)()`), and a call
  result used directly as a callee (`x |> make_fn()()`) are errors. A local
  binding can name a callable produced by an expression.

Lookup, dispatch, type checking, and argument binding follow the ordinary
rules of the resulting call. Insertion precedes keyword matching, rest
packing, and default selection. `xs |> pad(4, ..)` binds as `pad(xs, 4, ..)`.
Under RFC-0256, `x |> send(..args)` is an error because inserting `x` leaves
the row section alongside another argument. Constructor whole-row calls
follow RFC-0100's corresponding argument rules.

A bare hole, as in `xs |> pad(_, ..)`, is an error. An explicitly delimited
hole section can appear as an ordinary stage argument under RFC-0205.

### 2. Evaluation order

Evaluate the left operand once, then evaluate the stage's callee or receiver
as required by the call, then its written arguments from left to right.
Evaluate any requested defaults after the explicit arguments, according to
RFC-0248, then invoke the call. For a method stage, the receiver still binds
to the receiver parameter even though the input evaluates first.

```metel
read_input() |> make_sink().write(label()) |> finish()
```

This evaluates `read_input()`, `make_sink()`, and `label()` in that order,
then invokes `write`, then calls `finish` with its result. The ordinary call
`make_sink().write(read_input(), label())` has the same argument binding and
evaluates its receiver first.

Apply ordinary argument move, borrow, and reborrow rules to the input at its
evaluation position. The pipeline does not introduce a source binding or a
closure around the call. If evaluating the input exits early, the callee or
receiver and the written arguments are skipped. A preceding stage finishes
before any part of a later stage is evaluated.

### 3. Propagation and precedence

A trailing `?` on a stage applies to the result of the call after inserting
the input. It follows the ordinary error-propagation rules and exits the
enclosing function or closure on failure. On success, the unwrapped value
becomes the stage result.

```metel
raw |> parse()? |> make_sink().write()
```

This first calls `parse(raw)`. If propagation exits, `make_sink()` and `write`
are skipped. The grouping `(raw |> parse())? |> make_sink().write()` has the
same behavior.

Pipelines associate to the left and bind more loosely than other binary
operators. `a || b |> f()` binds as `(a || b) |> f()`. Trailing stage `?`
is part of the stage. To apply another operator to the pipeline's result,
group the pipeline first. For example, write `(xs |> len()) == 0` or
`(raw |> parse()?) as i64`. Ungrouped forms such as `xs |> len() == 0`,
`x |> f() + 1`, and `x |> f() as i64` are errors.

## Interactions

- **RFC-0100 and RFC-0228:** ordinary construction and method selection
  apply after adding the pipeline argument.
- **RFC-0205:** hole sections can appear as ordinary arguments. The
  proposals are independent.
- **RFC-0223, RFC-0247, RFC-0248, and RFC-0256:** the complete argument list
  follows ordinary binding, including the rules for defaults and whole-row
  argument expansion.
- **RFC-0203:** list comprehensions overlap with map and filter pipelines.
  A pipeline can call ordinary functions regardless of whether a
  comprehension is available.

## Alternatives considered

- Thread the input into the last argument. The first position matches the
  data-first calls motivating the proposal.
- Look for a method on the type of the input before resolving a free call.
  Adding a method could redirect existing code. Ordinary call lookup is
  independent of same-named methods on the input.
- Accept an unapplied name as a stage. Requiring the call gives every stage an
  explicit argument list.
- Preserve ordinary receiver-first evaluation. Evaluating the input first keeps a
  later receiver from running before an earlier stage.
- Require grouping before applying `?` to a pipeline result. Allowing trailing
  `?` on the stage keeps fallible steps visible in the chain.
- Keep nested calls or introduce function composition alone. A pipeline gives a
  left-to-right spelling for an immediate chain of calls.

## 4. Closure syntax

`|>` is a pipeline token between expressions. `||` can still begin a nullary
closure in operand position, and closure parameters retain their ordinary bars.

```metel
|| { 42 } |> run()          // run(|| { 42 })
xs |> map(|n| { n + 1 })    // map(xs, |n| { n + 1 })
```

## Decision

**Outcome:** Accepted. Pipeline inputs bind as the first positional argument
of a written call and evaluate before the stage's callee or receiver. Stage
results support postfix propagation. Ordinary lookup and argument binding
keep pipelines independent of hole sections and function composition.
