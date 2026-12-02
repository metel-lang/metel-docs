---
sidebar_position: 12
---

# Pipelines

> **Pending** metel-core#2265

A pipeline passes an input to a written call. The input [binds as the first
positional argument](#spec.expressions.pipelines.legality-2) and
[evaluates before the stage](#spec.expressions.pipelines.dynamics-1).

## Stage syntax

A stage [is a written call with an optional trailing
`?`](#spec.expressions.pipelines.legality-1). A path can name a function,
an associated function, a callable value, or a constructor. A method stage
supplies its receiver explicitly.

<!-- doc-example: skip reason="Pipeline syntax awaits the compiler implementation." -->
```metel
pub struct Point { pub x: i64, pub y: i64 }

fun main() {
    let negate := |n: i64| { -n };
    let point := 3 |> negate() |> Point(y = 0);
    assert(point.x == -3);
    assert(point.y == 0);
}
```

Here, `negate()` receives `3`, and the constructor binds as `Point(-3, y = 0)`.
The receiver of a method stage is already written. For example,
`value |> make_sink().write()` passes `value` as an argument to `write`.
To use a callable returned by another call as a stage, bind it to a local
name first.

A pipeline [associates to the left and binds below other binary
operators](#spec.expressions.pipelines.legality-1). In `a || b |> f()`,
the Boolean expression supplies the input. To compare the pipeline result,
write `(xs |> len()) == 0`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.expressions.pipelines.legality-1}

The token `|>` combines an input expression and a stage. Pipelines associate
to the left and bind more loosely than every other binary operator. A stage
consists of a written call with parentheses and an optional postfix `?`.
The call is either a call through a path or a written receiver method call.
Explicit generic arguments are permitted where permitted by the call.
A bare path, a call through a parenthesized callee, a direct call of a call
result, or a stage with another operator applied outside the call is an
error. Parenthesizing a completed pipeline allows ordinary expression
operators to apply to its result. The token `||` retains its ordinary uses
as Boolean disjunction and as the opening bars of a nullary closure.

<!-- rfc.py:last_reviewed ac4cde019abf5a8926f36a0d4ada7d0170205a73 -->

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2265" reason="Pipeline parsing and stage validation are pending." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0204](../../../rfcs/3-integrated/rfc-0204-pipelines-and-function-composition.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2265: Pipeline parsing and stage validation are pending._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.expressions.pipelines.legality-2}

The outermost stage call receives the pipeline input as its first
positional argument, after any written receiver. The written path or
receiver determines the call target by ordinary lookup and dispatch.
A same-named method on the input does not participate in lookup.
Type checking and argument binding apply to the call with its inserted
argument. Keyword arguments, rest parameters, requested defaults, and
constructor visibility follow their ordinary rules. A whole-row argument
form that requires a sole explicit argument is rejected once insertion
adds a positional argument. A bare hole cannot stand for the input.
A trailing `?` is checked against the call result and the enclosing
function or closure's return type under the ordinary propagation rules.

<!-- rfc.py:last_reviewed ac4cde019abf5a8926f36a0d4ada7d0170205a73 -->

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2265" reason="Pipeline argument insertion and stage type checking are pending." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0204](../../../rfcs/3-integrated/rfc-0204-pipelines-and-function-composition.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2265: Pipeline argument insertion and stage type checking are pending._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Evaluation and propagation

[The input evaluates once](#spec.expressions.pipelines.dynamics-1), before
the callee or receiver and the stage's written arguments. In
`read_input() |> make_sink().write(label())`, the calls to `read_input`,
`make_sink`, and `label` occur in that order. The receiver still binds to
the receiver parameter of `write`.

[A stage-ending `?` applies to the result of that stage's
call](#spec.expressions.pipelines.dynamics-2). In the following example,
`finish` runs only on success.

<!-- doc-example: skip reason="Pipeline syntax awaits the compiler implementation." -->
```metel
fun positive(n: i64) -> Option<i64> {
    if (n <= 0) { return None; }
    Some(value = n)
}

fun finish(n: i64) -> Option<i64> {
    Some(value = n * 2)
}

fun run(n: i64) -> Option<i64> {
    n |> positive()? |> finish()
}

fun main() {
    assert(run(3).unwrap_or(0) == 6);
    assert(run(-3).unwrap_or(0) == 0);
}
```

The same propagation boundary is written explicitly as
`(n |> positive())? |> finish()`. See [error
propagation](../functions/error-propagation.md) for the return and cleanup
rules.

<details>
<summary>Formal rules</summary>

##### Dynamic Semantics {#spec.expressions.pipelines.dynamics-1}

Evaluate the input exactly once, then evaluate the stage's callee or
receiver, then its written arguments from left to right. Evaluate any
selected defaults after the explicit arguments, then invoke the call.
Apply ordinary argument move, borrow, and reborrow rules to the input at
its evaluation position. The pipeline introduces no source binding or
closure. If evaluation exits early, the remaining parts of the stage and
any later stages are skipped. A stage finishes before any part of the next
stage evaluates.

<!-- rfc.py:last_reviewed ac4cde019abf5a8926f36a0d4ada7d0170205a73 -->

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2265" reason="Pipeline evaluation order and argument ownership are pending." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0204](../../../rfcs/3-integrated/rfc-0204-pipelines-and-function-composition.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2265: Pipeline evaluation order and argument ownership are pending._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.expressions.pipelines.dynamics-2}

A trailing stage `?` propagates from the stage call's result using the
ordinary error-propagation rules. On success, the unwrapped value is the
stage result. On failure, control exits the enclosing function or closure
and no part of any later stage evaluates.

<!-- rfc.py:last_reviewed ac4cde019abf5a8926f36a0d4ada7d0170205a73 -->

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2265" reason="Propagation from pipeline stages is pending." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0204](../../../rfcs/3-integrated/rfc-0204-pipelines-and-function-composition.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2265: Propagation from pipeline stages is pending._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>
