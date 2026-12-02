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

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle">
<summary>Tested by (7)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InBpcGVsaW5lX2NhbGxzLm10bCIsInNvdXJjZSI6InB1YiBzdHJ1Y3QgUG9pbnQgeyBwdWIgeDogaTY0LCBwdWIgeTogaTY0IH1cblxuZXh0ZW5kIFBvaW50IHtcbiAgICBmdW4gb25fYXhpcyh4OiBpNjQpIC0+IFBvaW50IHsgUG9pbnQoeCwgeSA9IDApIH1cbn1cblxuZnVuIHR3aWNlKG46IGk2NCkgLT4gaTY0IHsgbiAqIDIgfVxuZnVuIGlkZW50aXR5PFQ+KHZhbHVlOiBUKSAtPiBUIHsgdmFsdWUgfVxuZnVuIGFwcGx5KGNhbGxiYWNrOiB8IHwgLT4gaTY0KSAtPiBpNjQgeyBjYWxsYmFjaygpIH1cbmZ1biBpbnZlcnQodmFsdWU6IGJvb2xlYW4pIC0+IGJvb2xlYW4geyAhdmFsdWUgfVxuXG5mdW4gdGhyb3VnaF9nZW5lcmljPFQ+KHZhbHVlOiBUKSAtPiBUIHtcbiAgICB2YWx1ZSB8PiBpZGVudGl0eSgpXG59XG5cbmZ1biBtYWluKCkge1xuICAgIGxldCBuZWdhdGUgOj0gfG46IGk2NHwgeyAtbiB9O1xuICAgIGxldCBwb2ludCA6PSAzIHw+IG5lZ2F0ZSgpIHw+IFBvaW50KHkgPSAwKTtcbiAgICBhc3NlcnQocG9pbnQueCA9PSAtMyk7XG4gICAgYXNzZXJ0KHBvaW50LnkgPT0gMCk7XG4gICAgYXNzZXJ0KCgzIHw+IHR3aWNlKCkgfD4gUG9pbnQ6Om9uX2F4aXMoKSkueCA9PSA2KTtcbiAgICBhc3NlcnQoKDMgfD4gaWRlbnRpdHk6OjxpNjQ+KCkgfD4gdGhyb3VnaF9nZW5lcmljKCkpID09IDMpO1xuICAgIGFzc2VydCgofHwgeyA0MiB9IHw+IGFwcGx5KCkpID09IDQyKTtcbiAgICBhc3NlcnQoKHRydWUgfHwgZmFsc2UgfD4gaW52ZXJ0KCkpID09IGZhbHNlKTtcbiAgICBhc3NlcnQoKDMgKyA0IHw+IHR3aWNlKCkpID09IDE0KTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2Z1bmN0aW9ucy9waXBlbGluZV9jYWxscy5tdGwiLCJuYW1lIjoicGlwZWxpbmVfY2FsbHMubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlAwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjIiLCJzdGF0dXMiOiJwYXJzZV9lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6InBpcGVsaW5lX3JlamVjdHNfYmFyZS5tdGwiLCJzb3VyY2UiOiJmdW4gbWFpbigpIHtcbiAgICAxIHw+IGY7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL3BhcnNpbmcvcGlwZWxpbmVfcmVqZWN0c19iYXJlLm10bCIsIm5hbWUiOiJwaXBlbGluZV9yZWplY3RzX2JhcmUubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlAwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjIiLCJzdGF0dXMiOiJwYXJzZV9lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6InBpcGVsaW5lX3JlamVjdHNfYmluYXJ5Lm10bCIsInNvdXJjZSI6ImZ1biBtYWluKCkge1xuICAgIDEgfD4gZigpICsgMTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvcGFyc2luZy9waXBlbGluZV9yZWplY3RzX2JpbmFyeS5tdGwiLCJuYW1lIjoicGlwZWxpbmVfcmVqZWN0c19iaW5hcnkubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlAwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjIiLCJzdGF0dXMiOiJwYXJzZV9lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6InBpcGVsaW5lX3JlamVjdHNfY29tcHV0ZWQubXRsIiwic291cmNlIjoiZnVuIG1haW4oKSB7XG4gICAgMSB8PiBmKCkoKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvcGFyc2luZy9waXBlbGluZV9yZWplY3RzX2NvbXB1dGVkLm10bCIsIm5hbWUiOiJwaXBlbGluZV9yZWplY3RzX2NvbXB1dGVkLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlAwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjIiLCJzdGF0dXMiOiJwYXJzZV9lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6InBpcGVsaW5lX3JlamVjdHNfZ3JvdXBlZF9zdGFnZS5tdGwiLCJzb3VyY2UiOiJmdW4gbWFpbigpIHtcbiAgICAxIHw+IChzaW5rLndyaXRlKCkpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9wYXJzaW5nL3BpcGVsaW5lX3JlamVjdHNfZ3JvdXBlZF9zdGFnZS5tdGwiLCJuYW1lIjoicGlwZWxpbmVfcmVqZWN0c19ncm91cGVkX3N0YWdlLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlAwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjIiLCJzdGF0dXMiOiJwYXJzZV9lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6InBpcGVsaW5lX3JlamVjdHNfcGFyZW50aGVzaXplZC5tdGwiLCJzb3VyY2UiOiJmdW4gbWFpbigpIHtcbiAgICAxIHw+IChmKSgpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9wYXJzaW5nL3BpcGVsaW5lX3JlamVjdHNfcGFyZW50aGVzaXplZC5tdGwiLCJuYW1lIjoicGlwZWxpbmVfcmVqZWN0c19wYXJlbnRoZXNpemVkLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlAwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6IjIiLCJzdGF0dXMiOiJwYXJzZV9lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6InBpcGVsaW5lX3JlamVjdHNfcmVwZWF0ZWRfcHJvcGFnYXRpb24ubXRsIiwic291cmNlIjoiZnVuIG1haW4oKSB7XG4gICAgMSB8PiBmKCk/Pztcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvcGFyc2luZy9waXBlbGluZV9yZWplY3RzX3JlcGVhdGVkX3Byb3BhZ2F0aW9uLm10bCIsIm5hbWUiOiJwaXBlbGluZV9yZWplY3RzX3JlcGVhdGVkX3Byb3BhZ2F0aW9uLm10bCJ9"></details>
</details>
<!-- rfc.py:fixtures:end -->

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

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InBpcGVsaW5lX2NhbGxzLm10bCIsInNvdXJjZSI6InB1YiBzdHJ1Y3QgUG9pbnQgeyBwdWIgeDogaTY0LCBwdWIgeTogaTY0IH1cblxuZXh0ZW5kIFBvaW50IHtcbiAgICBmdW4gb25fYXhpcyh4OiBpNjQpIC0+IFBvaW50IHsgUG9pbnQoeCwgeSA9IDApIH1cbn1cblxuZnVuIHR3aWNlKG46IGk2NCkgLT4gaTY0IHsgbiAqIDIgfVxuZnVuIGlkZW50aXR5PFQ+KHZhbHVlOiBUKSAtPiBUIHsgdmFsdWUgfVxuZnVuIGFwcGx5KGNhbGxiYWNrOiB8IHwgLT4gaTY0KSAtPiBpNjQgeyBjYWxsYmFjaygpIH1cbmZ1biBpbnZlcnQodmFsdWU6IGJvb2xlYW4pIC0+IGJvb2xlYW4geyAhdmFsdWUgfVxuXG5mdW4gdGhyb3VnaF9nZW5lcmljPFQ+KHZhbHVlOiBUKSAtPiBUIHtcbiAgICB2YWx1ZSB8PiBpZGVudGl0eSgpXG59XG5cbmZ1biBtYWluKCkge1xuICAgIGxldCBuZWdhdGUgOj0gfG46IGk2NHwgeyAtbiB9O1xuICAgIGxldCBwb2ludCA6PSAzIHw+IG5lZ2F0ZSgpIHw+IFBvaW50KHkgPSAwKTtcbiAgICBhc3NlcnQocG9pbnQueCA9PSAtMyk7XG4gICAgYXNzZXJ0KHBvaW50LnkgPT0gMCk7XG4gICAgYXNzZXJ0KCgzIHw+IHR3aWNlKCkgfD4gUG9pbnQ6Om9uX2F4aXMoKSkueCA9PSA2KTtcbiAgICBhc3NlcnQoKDMgfD4gaWRlbnRpdHk6OjxpNjQ+KCkgfD4gdGhyb3VnaF9nZW5lcmljKCkpID09IDMpO1xuICAgIGFzc2VydCgofHwgeyA0MiB9IHw+IGFwcGx5KCkpID09IDQyKTtcbiAgICBhc3NlcnQoKHRydWUgfHwgZmFsc2UgfD4gaW52ZXJ0KCkpID09IGZhbHNlKTtcbiAgICBhc3NlcnQoKDMgKyA0IHw+IHR3aWNlKCkpID09IDE0KTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2Z1bmN0aW9ucy9waXBlbGluZV9jYWxscy5tdGwiLCJuYW1lIjoicGlwZWxpbmVfY2FsbHMubXRsIn0="></details>
<!-- rfc.py:fixtures:end -->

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

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (2)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDE5IiwiY29sIjpudWxsLCJjb250YWlucyI6InVzZSBvZiBtb3ZlZCB2YWx1ZSIsImxpbmUiOm51bGwsInN0YXR1cyI6InR5cGVjaGVja19lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6InBpcGVsaW5lX21vdmVzX2lucHV0X2JlZm9yZV9yZWNlaXZlci5tdGwiLCJzb3VyY2UiOiJzdHJ1Y3QgU2luayB7fVxuXG5leHRlbmQgU2luayB7XG4gICAgZnVuIGFjY2VwdDxUPihzZWxmLCBwYXlsb2FkOiBUKSAtPiAoKSB7fVxufVxuXG5mdW4gc2lua19mb3I8VD4ocGF5bG9hZDogJlQpIC0+IFNpbmsgeyBTaW5rKCkgfVxuXG5mdW4gcnVuPFQ+KHBheWxvYWQ6IFQpIC0+ICgpIHtcbiAgICBwYXlsb2FkIHw+IHNpbmtfZm9yKCZwYXlsb2FkKS5hY2NlcHQoKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL21vdmVfY2hlY2svcGlwZWxpbmVfbW92ZXNfaW5wdXRfYmVmb3JlX3JlY2VpdmVyLm10bCIsIm5hbWUiOiJwaXBlbGluZV9tb3Zlc19pbnB1dF9iZWZvcmVfcmVjZWl2ZXIubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InBpcGVsaW5lX29yZGVyX2FuZF9wcm9wYWdhdGlvbi5tdGwiLCJzb3VyY2UiOiJzdHJ1Y3QgU2luayB7IHNlZW46IGk2NCB9XG5zdHJ1Y3QgRnJhbWUgeyBwYXlsb2FkOiBMaXN0PGk2ND4gfVxuXG5mdW4gZnJvbV9wYXlsb2FkKHBheWxvYWQ6IExpc3Q8aTY0PikgLT4gU2luayB7XG4gICAgU2luayhzZWVuID0gMClcbn1cblxuZnVuIG5leHQodHJhY2U6ICZ2YXIgaTY0LCBkaWdpdDogaTY0KSAtPiBpNjQge1xuICAgICp0cmFjZSA9ICp0cmFjZSAqIDEwICsgZGlnaXQ7XG4gICAgZGlnaXRcbn1cblxuZnVuIG1ha2Vfc2luayh0cmFjZTogJnZhciBpNjQsIGRpZ2l0OiBpNjQpIC0+IFNpbmsge1xuICAgIFNpbmsoc2VlbiA9IG5leHQodHJhY2UsIGRpZ2l0KSlcbn1cblxuZXh0ZW5kIFNpbmsge1xuICAgIGZ1biB3cml0ZShzZWxmLCBpbnB1dDogaTY0LCBmaXJzdDogaTY0LCBzZWNvbmQ6IGk2NCkgLT4gaTY0IHtcbiAgICAgICAgaW5wdXQgKiAxMDAwICsgc2VsZi5zZWVuICogMTAwICsgZmlyc3QgKiAxMCArIHNlY29uZFxuICAgIH1cblxuICAgIGZ1biBmaW5pc2hfbGVuZ3RoKHNlbGYsIGlucHV0OiBpNjQpIC0+IGk2NCB7IGlucHV0IH1cblxuICAgIGZ1biBmaW5pc2goc2VsZiwgaW5wdXQ6IGk2NCkgLT4gaTY0IHtcbiAgICAgICAgaW5wdXQgKiAxMCArIHNlbGYuc2VlblxuICAgIH1cbn1cblxuZnVuIHBvc2l0aXZlKGlucHV0OiBpNjQpIC0+IE9wdGlvbjxpNjQ+IHtcbiAgICBpZiAoaW5wdXQgPD0gMCkgeyByZXR1cm4gTm9uZTsgfVxuICAgIFNvbWUodmFsdWUgPSBpbnB1dClcbn1cblxuZnVuIHJ1bihpbnB1dDogaTY0LCB0cmFjZTogJnZhciBpNjQpIC0+IE9wdGlvbjxpNjQ+IHtcbiAgICBsZXQgcmVzdWx0IDo9IGlucHV0IHw+IHBvc2l0aXZlKCk/IHw+IG1ha2Vfc2luayh0cmFjZSwgNikuZmluaXNoKCk7XG4gICAgU29tZSh2YWx1ZSA9IHJlc3VsdClcbn1cblxuZnVuIGJ1bXAodmFsdWU6ICZ2YXIgaTY0KSAtPiAoKSB7ICp2YWx1ZSArPSAxOyB9XG5cbmZ1biBtYWluKCkge1xuICAgIGxldCBmcmFtZSA6PSBGcmFtZShwYXlsb2FkID0gTGlzdDo6bmV3KCkpO1xuICAgIGxldCBsZW5ndGggOj0gZnJhbWUucGF5bG9hZC5sZW4oKSB8PiBmcm9tX3BheWxvYWQoZnJhbWUucGF5bG9hZCkuZmluaXNoX2xlbmd0aCgpO1xuICAgIGFzc2VydChsZW5ndGggPT0gMCk7XG4gICAgdmFyIHRyYWNlIDo9IDA7XG4gICAgbGV0IHJlc3VsdCA6PSBuZXh0KCZ2YXIgdHJhY2UsIDEpXG4gICAgICAgIHw+IG1ha2Vfc2luaygmdmFyIHRyYWNlLCAyKS53cml0ZShzZWNvbmQgPSBuZXh0KCZ2YXIgdHJhY2UsIDMpLCBmaXJzdCA9IG5leHQoJnZhciB0cmFjZSwgNCkpXG4gICAgICAgIHw+IG1ha2Vfc2luaygmdmFyIHRyYWNlLCA1KS5maW5pc2goKTtcbiAgICBhc3NlcnQodHJhY2UgPT0gMTIzNDUpO1xuICAgIGFzc2VydChyZXN1bHQgPT0gMTI0MzUpO1xuXG4gICAgYXNzZXJ0KHJ1bigwLCAmdmFyIHRyYWNlKS51bndyYXBfb3IoMCkgPT0gMCk7XG4gICAgYXNzZXJ0KHRyYWNlID09IDEyMzQ1KTtcbiAgICBhc3NlcnQocnVuKDcsICZ2YXIgdHJhY2UpLnVud3JhcF9vcigwKSA9PSA3Nik7XG4gICAgYXNzZXJ0KHRyYWNlID09IDEyMzQ1Nik7XG5cbiAgICB2YXIgdmFsdWUgOj0gMDtcbiAgICBsZXQgcmVmZXJlbmNlIDo9ICZ2YXIgdmFsdWU7XG4gICAgcmVmZXJlbmNlIHw+IGJ1bXAoKTtcbiAgICByZWZlcmVuY2UgfD4gYnVtcCgpO1xuICAgIGFzc2VydCh2YWx1ZSA9PSAyKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2Z1bmN0aW9ucy9waXBlbGluZV9vcmRlcl9hbmRfcHJvcGFnYXRpb24ubXRsIiwibmFtZSI6InBpcGVsaW5lX29yZGVyX2FuZF9wcm9wYWdhdGlvbi5tdGwifQ=="></details>
</details>
<!-- rfc.py:fixtures:end -->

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

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InBpcGVsaW5lX29yZGVyX2FuZF9wcm9wYWdhdGlvbi5tdGwiLCJzb3VyY2UiOiJzdHJ1Y3QgU2luayB7IHNlZW46IGk2NCB9XG5zdHJ1Y3QgRnJhbWUgeyBwYXlsb2FkOiBMaXN0PGk2ND4gfVxuXG5mdW4gZnJvbV9wYXlsb2FkKHBheWxvYWQ6IExpc3Q8aTY0PikgLT4gU2luayB7XG4gICAgU2luayhzZWVuID0gMClcbn1cblxuZnVuIG5leHQodHJhY2U6ICZ2YXIgaTY0LCBkaWdpdDogaTY0KSAtPiBpNjQge1xuICAgICp0cmFjZSA9ICp0cmFjZSAqIDEwICsgZGlnaXQ7XG4gICAgZGlnaXRcbn1cblxuZnVuIG1ha2Vfc2luayh0cmFjZTogJnZhciBpNjQsIGRpZ2l0OiBpNjQpIC0+IFNpbmsge1xuICAgIFNpbmsoc2VlbiA9IG5leHQodHJhY2UsIGRpZ2l0KSlcbn1cblxuZXh0ZW5kIFNpbmsge1xuICAgIGZ1biB3cml0ZShzZWxmLCBpbnB1dDogaTY0LCBmaXJzdDogaTY0LCBzZWNvbmQ6IGk2NCkgLT4gaTY0IHtcbiAgICAgICAgaW5wdXQgKiAxMDAwICsgc2VsZi5zZWVuICogMTAwICsgZmlyc3QgKiAxMCArIHNlY29uZFxuICAgIH1cblxuICAgIGZ1biBmaW5pc2hfbGVuZ3RoKHNlbGYsIGlucHV0OiBpNjQpIC0+IGk2NCB7IGlucHV0IH1cblxuICAgIGZ1biBmaW5pc2goc2VsZiwgaW5wdXQ6IGk2NCkgLT4gaTY0IHtcbiAgICAgICAgaW5wdXQgKiAxMCArIHNlbGYuc2VlblxuICAgIH1cbn1cblxuZnVuIHBvc2l0aXZlKGlucHV0OiBpNjQpIC0+IE9wdGlvbjxpNjQ+IHtcbiAgICBpZiAoaW5wdXQgPD0gMCkgeyByZXR1cm4gTm9uZTsgfVxuICAgIFNvbWUodmFsdWUgPSBpbnB1dClcbn1cblxuZnVuIHJ1bihpbnB1dDogaTY0LCB0cmFjZTogJnZhciBpNjQpIC0+IE9wdGlvbjxpNjQ+IHtcbiAgICBsZXQgcmVzdWx0IDo9IGlucHV0IHw+IHBvc2l0aXZlKCk/IHw+IG1ha2Vfc2luayh0cmFjZSwgNikuZmluaXNoKCk7XG4gICAgU29tZSh2YWx1ZSA9IHJlc3VsdClcbn1cblxuZnVuIGJ1bXAodmFsdWU6ICZ2YXIgaTY0KSAtPiAoKSB7ICp2YWx1ZSArPSAxOyB9XG5cbmZ1biBtYWluKCkge1xuICAgIGxldCBmcmFtZSA6PSBGcmFtZShwYXlsb2FkID0gTGlzdDo6bmV3KCkpO1xuICAgIGxldCBsZW5ndGggOj0gZnJhbWUucGF5bG9hZC5sZW4oKSB8PiBmcm9tX3BheWxvYWQoZnJhbWUucGF5bG9hZCkuZmluaXNoX2xlbmd0aCgpO1xuICAgIGFzc2VydChsZW5ndGggPT0gMCk7XG4gICAgdmFyIHRyYWNlIDo9IDA7XG4gICAgbGV0IHJlc3VsdCA6PSBuZXh0KCZ2YXIgdHJhY2UsIDEpXG4gICAgICAgIHw+IG1ha2Vfc2luaygmdmFyIHRyYWNlLCAyKS53cml0ZShzZWNvbmQgPSBuZXh0KCZ2YXIgdHJhY2UsIDMpLCBmaXJzdCA9IG5leHQoJnZhciB0cmFjZSwgNCkpXG4gICAgICAgIHw+IG1ha2Vfc2luaygmdmFyIHRyYWNlLCA1KS5maW5pc2goKTtcbiAgICBhc3NlcnQodHJhY2UgPT0gMTIzNDUpO1xuICAgIGFzc2VydChyZXN1bHQgPT0gMTI0MzUpO1xuXG4gICAgYXNzZXJ0KHJ1bigwLCAmdmFyIHRyYWNlKS51bndyYXBfb3IoMCkgPT0gMCk7XG4gICAgYXNzZXJ0KHRyYWNlID09IDEyMzQ1KTtcbiAgICBhc3NlcnQocnVuKDcsICZ2YXIgdHJhY2UpLnVud3JhcF9vcigwKSA9PSA3Nik7XG4gICAgYXNzZXJ0KHRyYWNlID09IDEyMzQ1Nik7XG5cbiAgICB2YXIgdmFsdWUgOj0gMDtcbiAgICBsZXQgcmVmZXJlbmNlIDo9ICZ2YXIgdmFsdWU7XG4gICAgcmVmZXJlbmNlIHw+IGJ1bXAoKTtcbiAgICByZWZlcmVuY2UgfD4gYnVtcCgpO1xuICAgIGFzc2VydCh2YWx1ZSA9PSAyKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2Z1bmN0aW9ucy9waXBlbGluZV9vcmRlcl9hbmRfcHJvcGFnYXRpb24ubXRsIiwibmFtZSI6InBpcGVsaW5lX29yZGVyX2FuZF9wcm9wYWdhdGlvbi5tdGwifQ=="></details>
<!-- rfc.py:fixtures:end -->

</details>
