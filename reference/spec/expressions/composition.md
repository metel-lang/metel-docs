---
sidebar_position: 13
---

# Function composition

`f >-> g` builds a function that calls `f` and passes its result to `g`. A chain
[is one closure](#spec.expressions.composition.legality-1), so it has no typing
rules of its own: inference, ownership, borrowing, effects, capabilities and the
result type are those of that closure.

## Chains

> **Pending** metel-core#2346 an operand must be a name, and the first a function declared in a module; any other operand is rejected with an error that says so.

<!-- doc-example: skip reason="the operator is implemented in part; this example is checked by its fixtures" -->
```metel
fun parse(s: String) -> Option<i64> { s.parse() }
fun double(n: i64) -> i64 { n * 2 }

fun main() {
    let f := parse >-> double;
    assert(f("21".to_string()).is_none() == false);
}
```

A chain [associates to the left and binds looser than arithmetic and casts,
tighter than ranges, comparison, `&&`, `||` and
`|>`](#spec.expressions.composition.legality-2). It means one closure whose
captures are fresh names initialized by the operands, left to right, so the
operands [evaluate once each when the chain is
evaluated](#spec.expressions.composition.dynamics-1), before the closure exists.
In `reader >-> make_parser()` the call to `make_parser` happens when the chain
is built, not when it is applied.

The closure's parameters are [all the parameters of the first operand's function
type, passed on unchanged](#spec.expressions.composition.legality-3). A function
value takes every parameter positionally: a default is not applied through a
value, and a keyword argument through a value is `T0041`. For an operand whose
type is a type parameter, the arity is that of its callable bound, and it must be
known where the chain is checked; otherwise the result is `T0002`. Every later
operand takes one parameter, the result of the stage before it. A tuple result is
not spread into several parameters, and a stage that returns `()` does not feed a
stage with no parameters: both are `T0004`.

Grouping does not change a chain without `?`. With `?` it does, because a
parenthesized chain is a closure of its own. A diagnostic about a call in a
chain is [reported at the operand of the stage
concerned](#spec.expressions.composition.legality-6).

## Fallible stages

A trailing `?` on an unparenthesized operand [applies to the result of that
stage's call, not to the operand](#spec.expressions.composition.legality-4). Only
the last `?` of an operand is the stage's: in `load()?? >-> f` the first belongs
to the operand. To obtain a function from a fallible expression, parenthesize
it: `(load_step()?) >-> f3`.

[`?` returns from the chain's
closure](#spec.expressions.composition.dynamics-2) under the rules of
[error propagation](../functions/error-propagation.md), converting errors
through `From`; the stages after a failure are not called. The chain returns what
its last stage returns, and after any `?` that must be a type of the same family:
`Result` with a convertible error, or `Option`. A `?` on the last stage applies
to the closure's own result position. A plain last stage after a `?` is `T0001`:
nothing wraps it in `Ok` or `Some`.

## Operands and capabilities

An operand is [any value that can be called with the arguments of its
stage](#spec.expressions.composition.legality-5): a function value, including a
named function, or a value whose type is a type parameter with a callable bound.
The operands are captured by value under the ordinary capture rules, so a
non-`Copy` operand, such as a closure that holds a `String`, is moved into the
chain and using it afterwards is `T0019`. A named function value is `Copy`.

Whether the result is `once` or `var` is [inferred from the
closure](#spec.expressions.composition.legality-1): calling a captured `once`
function consumes it, and calling a captured `var` function mutates it. A chain over a `CallOnce` operand is `once` and cannot be returned
as a reusable function. An operand with an open rest parameter is an error
because nothing fixes its arity; a written function type fixes it. The result is
a function value, and it is not generic even when an operand is.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.expressions.composition.legality-1}

An unparenthesized chain of `>->` is one expression, whatever its length. It
means one closure literal whose captures are fresh names initialized by the
operands, left to right, and whose body calls them in order, applying `?` where
the operand has a trailing `?`. The names cannot be written by a program.

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0258](../../../rfcs/3-integrated/rfc-0258-function-composition.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

##### Legality Rule {#spec.expressions.composition.legality-2}

`>->` is one token, taken by longest match. It associates to the left and sits
between the range and the additive levels: `range_expr = compose_expr (range_op
compose_expr)?` and `compose_expr = add_expr (">->" add_expr)*`.

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0258](../../../rfcs/3-integrated/rfc-0258-function-composition.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

##### Legality Rule {#spec.expressions.composition.legality-3}

The closure's parameters are the parameters of the first operand's function
type, in order. Each later operand is called with the single result of the
stage before it.

<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

##### Legality Rule {#spec.expressions.composition.legality-4}

A trailing `?` on an operand is applied to the result of that operand's call.
It is the last `?` written on the operand.

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0258](../../../rfcs/3-integrated/rfc-0258-function-composition.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

##### Legality Rule {#spec.expressions.composition.legality-5}

An operand is a value callable with the arguments of its stage. An operand with
an open rest parameter is an error.

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0258](../../../rfcs/3-integrated/rfc-0258-function-composition.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

##### Legality Rule {#spec.expressions.composition.legality-6}

A diagnostic arising from a stage's call is reported at that stage's operand.

<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

##### Dynamic Semantics {#spec.expressions.composition.dynamics-1}

Evaluate the operands once each, left to right, producing the closure's
captures, then create the closure. Applying the closure calls the operands in
order.

<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

##### Dynamic Semantics {#spec.expressions.composition.dynamics-2}

A `?` on a stage exits the closure with the failure, converted as for any `?`
in a closure, and no later stage is called.

<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

</details>
