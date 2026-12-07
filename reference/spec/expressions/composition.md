---
sidebar_position: 13
---

# Function composition

`f >-> g` builds a function that calls `f` and passes its result to `g`. A chain
[is one closure](#spec.expressions.composition.legality-1), so it has no typing
rules of its own: inference, ownership, borrowing, effects, capabilities and the
result type are those of that closure.

## Chains

> **Pending** metel-core#2401 the first operand must be a function declared in a module or a closure literal, because the chain's parameters are counted from it before types are known; any other first operand, a call or a local, is rejected with an error that says so.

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


<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0258](../../../rfcs/3-integrated/rfc-0258-function-composition.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (2)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE3XzBfY29tcG9zZV9jaGFpbl9jYWxsc19lYWNoX3N0YWdlX2luX29yZGVyLm10bCIsInNvdXJjZSI6ImZ1biBpbmMoeDogaTY0KSAtPiBpNjQgeyB4ICsgMSB9XG5mdW4gZGJsKHg6IGk2NCkgLT4gaTY0IHsgeCAqIDIgfVxuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgdHdvIDo9IGluYyA+LT4gZGJsO1xuICAgIGFzc2VydCh0d28oMykgPT0gOCk7XG4gICAgYXNzZXJ0KHR3byg0KSA9PSAxMCk7XG4gICAgbGV0IHRocmVlIDo9IGluYyA+LT4gZGJsID4tPiBpbmM7XG4gICAgYXNzZXJ0KHRocmVlKDMpID09IDkpO1xuICAgIC8vIEEgbG9jYWwgdGhhdCBob2xkcyBhIGZ1bmN0aW9uIGlzIGFuIG9wZXJhbmQgdG9vLlxuICAgIGxldCB0cmlwbGUgOj0gfHg6IGk2NHwgeyB4ICogMyB9O1xuICAgIGxldCBtaXhlZCA6PSBpbmMgPi0+IHRyaXBsZTtcbiAgICBhc3NlcnQobWl4ZWQoMSkgPT0gNik7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9jb21wb3NpdGlvbi92MF8xN18wX2NvbXBvc2VfY2hhaW5fY2FsbHNfZWFjaF9zdGFnZV9pbl9vcmRlci5tdGwiLCJuYW1lIjoidjBfMTdfMF9jb21wb3NlX2NoYWluX2NhbGxzX2VhY2hfc3RhZ2VfaW5fb3JkZXIubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDE5IiwiY29sIjpudWxsLCJjb250YWlucyI6InVzZSBvZiBtb3ZlZCB2YWx1ZSBgc3RlcGAiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJ2MF8xN18wX25lZ19jb21wb3NlX25vbl9jb3B5X2xvY2FsX3VzZWRfdHdpY2VfaXNfdDAwMTkubXRsIiwic291cmNlIjoiLy8gUkZDLTAyNTggc2VjdGlvbiAxIC8gUkZDLTAyNzMgc2VjdGlvbiA0OiBhIGxvY2FsIG9wZXJhbmQgbW92ZXMgaW50byB0aGUgY2hhaW4sIHNvIHRoZSBzYW1lIG5vbi1gQ29weWAgbG9jYWwgdXNlZCBhcyB0d29cbi8vIG9wZXJhbmRzIGlzIGEgdXNlIGFmdGVyIG1vdmUuXG5mdW4gaWQoeDogaTY0KSAtPiBpNjQgeyB4IH1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IG4gOj0gXCJ4XCIudG9fc3RyaW5nKCk7XG4gICAgbGV0IHN0ZXAgOj0gW25dIHx5OiBpNjR8IC0+IGk2NCB7IHkgKyBuLmxlbigpIH07XG4gICAgbGV0IGYgOj0gaWQgPi0+IHN0ZXAgPi0+IHN0ZXA7IC8vIEVSUk9SW1QwMDE5XVxufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvY29tcG9zaXRpb24vdjBfMTdfMF9uZWdfY29tcG9zZV9ub25fY29weV9sb2NhbF91c2VkX3R3aWNlX2lzX3QwMDE5Lm10bCIsIm5hbWUiOiJ2MF8xN18wX25lZ19jb21wb3NlX25vbl9jb3B5X2xvY2FsX3VzZWRfdHdpY2VfaXNfdDAwMTkubXRsIn0="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.expressions.composition.legality-2}

`>->` is one token, taken by longest match. It associates to the left and sits
between the range and the additive levels: `range_expr = compose_expr (range_op
compose_expr)?` and `compose_expr = add_expr (">->" add_expr)*`.


<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0258](../../../rfcs/3-integrated/rfc-0258-function-composition.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (2)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE3XzBfY29tcG9zZV9jaGFpbl9hcHBsaWVzX2luX2FfcGlwZWxpbmUubXRsIiwic291cmNlIjoiZnVuIGluYyh4OiBpNjQpIC0+IGk2NCB7IHggKyAxIH1cbmZ1biBkYmwoeDogaTY0KSAtPiBpNjQgeyB4ICogMiB9XG5cbmZ1biBtYWluKCkge1xuICAgIGxldCBmIDo9IGluYyA+LT4gZGJsO1xuICAgIGFzc2VydCgoMyB8PiBmKCkpID09IDgpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvY29tcG9zaXRpb24vdjBfMTdfMF9jb21wb3NlX2NoYWluX2FwcGxpZXNfaW5fYV9waXBlbGluZS5tdGwiLCJuYW1lIjoidjBfMTdfMF9jb21wb3NlX2NoYWluX2FwcGxpZXNfaW5fYV9waXBlbGluZS5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE3XzBfY29tcG9zZV9jaGFpbl9jYWxsc19lYWNoX3N0YWdlX2luX29yZGVyLm10bCIsInNvdXJjZSI6ImZ1biBpbmMoeDogaTY0KSAtPiBpNjQgeyB4ICsgMSB9XG5mdW4gZGJsKHg6IGk2NCkgLT4gaTY0IHsgeCAqIDIgfVxuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgdHdvIDo9IGluYyA+LT4gZGJsO1xuICAgIGFzc2VydCh0d28oMykgPT0gOCk7XG4gICAgYXNzZXJ0KHR3byg0KSA9PSAxMCk7XG4gICAgbGV0IHRocmVlIDo9IGluYyA+LT4gZGJsID4tPiBpbmM7XG4gICAgYXNzZXJ0KHRocmVlKDMpID09IDkpO1xuICAgIC8vIEEgbG9jYWwgdGhhdCBob2xkcyBhIGZ1bmN0aW9uIGlzIGFuIG9wZXJhbmQgdG9vLlxuICAgIGxldCB0cmlwbGUgOj0gfHg6IGk2NHwgeyB4ICogMyB9O1xuICAgIGxldCBtaXhlZCA6PSBpbmMgPi0+IHRyaXBsZTtcbiAgICBhc3NlcnQobWl4ZWQoMSkgPT0gNik7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9jb21wb3NpdGlvbi92MF8xN18wX2NvbXBvc2VfY2hhaW5fY2FsbHNfZWFjaF9zdGFnZV9pbl9vcmRlci5tdGwiLCJuYW1lIjoidjBfMTdfMF9jb21wb3NlX2NoYWluX2NhbGxzX2VhY2hfc3RhZ2VfaW5fb3JkZXIubXRsIn0="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.expressions.composition.legality-3}

The closure's parameters are the parameters of the first operand's function
type, in order. Each later operand is called with the single result of the
stage before it.

<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (3)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE3XzBfY29tcG9zZV9jbG9zdXJlX2xpdGVyYWxfb3BlcmFuZHMubXRsIiwic291cmNlIjoiLy8gUkZDLTAyNTggc2VjdGlvbiAxOiBhIGNsb3N1cmUgbGl0ZXJhbCBpcyBhbiBvcGVyYW5kIGxpa2UgYW55IG90aGVyLCBhbmQgYXMgdGhlIGZpcnN0IG9wZXJhbmQgaXRzIHBhcmFtZXRlcnMgYXJlIHRoZVxuLy8gY2hhaW4ncy5cbmZ1biBkb3VibGUoeDogaTY0KSAtPiBpNjQgeyB4ICogMiB9XG5cbmZ1biBtYWluKCkge1xuICAgIGxldCBhZnRlciA6PSBkb3VibGUgPi0+IHx5OiBpNjR8IC0+IGk2NCB7IHkgKyAxIH07XG4gICAgYXNzZXJ0KGFmdGVyKDUpID09IDExKTtcblxuICAgIGxldCBiZWZvcmUgOj0gKHxhOiBpNjQsIGI6IGk2NHwgLT4gaTY0IHsgYSArIGIgfSkgPi0+IGRvdWJsZTtcbiAgICBhc3NlcnQoYmVmb3JlKDIsIDMpID09IDEwKTtcblxuICAgIGxldCBpbmZlcnJlZCA6PSBkb3VibGUgPi0+IHx5fCB7IHkgKyAxIH07XG4gICAgYXNzZXJ0KGluZmVycmVkKDUpID09IDExKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2NvbXBvc2l0aW9uL3YwXzE3XzBfY29tcG9zZV9jbG9zdXJlX2xpdGVyYWxfb3BlcmFuZHMubXRsIiwibmFtZSI6InYwXzE3XzBfY29tcG9zZV9jbG9zdXJlX2xpdGVyYWxfb3BlcmFuZHMubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE3XzBfY29tcG9zZV90YWtlc19ldmVyeV9wYXJhbWV0ZXJfb2ZfdGhlX2ZpcnN0X29wZXJhbmQubXRsIiwic291cmNlIjoiZnVuIHNldmVuKCkgLT4gaTY0IHsgNyB9XG5mdW4gYWRkKHg6IGk2NCwgeTogaTY0KSAtPiBpNjQgeyB4ICsgeSB9XG5mdW4gZGJsKHg6IGk2NCkgLT4gaTY0IHsgeCAqIDIgfVxuZnVuIGlkPFQ+KHg6IFQpIC0+IFQgeyB4IH1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IG5vbmUgOj0gc2V2ZW4gPi0+IGRibDtcbiAgICBhc3NlcnQobm9uZSgpID09IDE0KTtcbiAgICBsZXQgYm90aCA6PSBhZGQgPi0+IGRibDtcbiAgICBhc3NlcnQoYm90aCgxLCAyKSA9PSA2KTtcbiAgICBsZXQgZ2VuZXJpYyA6PSBpZCA+LT4gZGJsO1xuICAgIGFzc2VydChnZW5lcmljKDMpID09IDYpO1xuICAgIGxldCB0eXBlZDogZnVuKGk2NCk6IGk2NCA6PSBpZCA+LT4gZGJsO1xuICAgIGFzc2VydCh0eXBlZCg1KSA9PSAxMCk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9jb21wb3NpdGlvbi92MF8xN18wX2NvbXBvc2VfdGFrZXNfZXZlcnlfcGFyYW1ldGVyX29mX3RoZV9maXJzdF9vcGVyYW5kLm10bCIsIm5hbWUiOiJ2MF8xN18wX2NvbXBvc2VfdGFrZXNfZXZlcnlfcGFyYW1ldGVyX29mX3RoZV9maXJzdF9vcGVyYW5kLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDA0IiwiY29sIjpudWxsLCJjb250YWlucyI6ImV4cGVjdGVkIDIgYXJndW1lbnQiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJ2MF8xN18wX25lZ19jb21wb3NlX2xhdGVyX3N0YWdlX2FyaXR5X21pc21hdGNoLm10bCIsInNvdXJjZSI6ImZ1biBpbmMoeDogaTY0KSAtPiBpNjQgeyB4ICsgMSB9XG5mdW4gYWRkKHg6IGk2NCwgeTogaTY0KSAtPiBpNjQgeyB4ICsgeSB9XG5cbmZ1biBtYWluKCkge1xuICAgIC8vIEEgbGF0ZXIgc3RhZ2UgdGFrZXMgb25lIHBhcmFtZXRlciwgdGhlIHJlc3VsdCBvZiB0aGUgc3RhZ2UgYmVmb3JlIGl0LlxuICAgIGxldCBmIDo9IGluYyA+LT4gYWRkO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy90eXBlY2hlY2tpbmcvY29tcG9zaXRpb24vdjBfMTdfMF9uZWdfY29tcG9zZV9sYXRlcl9zdGFnZV9hcml0eV9taXNtYXRjaC5tdGwiLCJuYW1lIjoidjBfMTdfMF9uZWdfY29tcG9zZV9sYXRlcl9zdGFnZV9hcml0eV9taXNtYXRjaC5tdGwifQ=="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.expressions.composition.legality-4}

A trailing `?` on an operand is applied to the result of that operand's call.
It is the last `?` written on the operand.


<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0258](../../../rfcs/3-integrated/rfc-0258-function-composition.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (2)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE3XzBfY29tcG9zZV9xdWVzdGlvbl9yZXR1cm5zX2Zyb21fdGhlX2NoYWluLm10bCIsInNvdXJjZSI6ImZ1biBwb3NpdGl2ZShuOiBpNjQpIC0+IE9wdGlvbjxpNjQ+IHtcbiAgICBpZiAobiA+IDApIHsgU29tZSh2YWx1ZSA9IG4pIH0gZWxzZSB7IE5vbmUgfVxufVxuZnVuIG5leHQobjogaTY0KSAtPiBPcHRpb248aTY0PiB7IFNvbWUodmFsdWUgPSBuICsgMSkgfVxuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgZiA6PSBwb3NpdGl2ZT8gPi0+IG5leHQ7XG4gICAgYXNzZXJ0KGYoMykudW53cmFwX29yKDApID09IDQpO1xuICAgIGFzc2VydChmKC0xKS51bndyYXBfb3IoNykgPT0gNyk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9jb21wb3NpdGlvbi92MF8xN18wX2NvbXBvc2VfcXVlc3Rpb25fcmV0dXJuc19mcm9tX3RoZV9jaGFpbi5tdGwiLCJuYW1lIjoidjBfMTdfMF9jb21wb3NlX3F1ZXN0aW9uX3JldHVybnNfZnJvbV90aGVfY2hhaW4ubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAxIiwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCB1bmlmeSIsImxpbmUiOm51bGwsInN0YXR1cyI6InR5cGVjaGVja19lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE3XzBfbmVnX2NvbXBvc2VfcGxhaW5fbGFzdF9zdGFnZV9hZnRlcl9xdWVzdGlvbi5tdGwiLCJzb3VyY2UiOiJmdW4gYShuOiBpNjQpIC0+IE9wdGlvbjxpNjQ+IHsgU29tZSh2YWx1ZSA9IG4pIH1cbmZ1biBiKG46IGk2NCkgLT4gaTY0IHsgbiB9XG5cbmZ1biBtYWluKCkge1xuICAgIC8vIE5vdGhpbmcgd3JhcHMgYGJgJ3MgcmVzdWx0IGluIGBTb21lYCwgc28gdGhlIGNoYWluJ3MgcmVzdWx0IGlzIG5vdCBhbiBgT3B0aW9uYC5cbiAgICBsZXQgZiA6PSBhPyA+LT4gYjtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL2NvbXBvc2l0aW9uL3YwXzE3XzBfbmVnX2NvbXBvc2VfcGxhaW5fbGFzdF9zdGFnZV9hZnRlcl9xdWVzdGlvbi5tdGwiLCJuYW1lIjoidjBfMTdfMF9uZWdfY29tcG9zZV9wbGFpbl9sYXN0X3N0YWdlX2FmdGVyX3F1ZXN0aW9uLm10bCJ9"></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.expressions.composition.legality-5}

An operand is a value callable with the arguments of its stage. An operand with
an open rest parameter is an error.


<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0258](../../../rfcs/3-integrated/rfc-0258-function-composition.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (3)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE3XzBfY29tcG9zZV92YXJfb3BlcmFuZF9rZWVwc19pdHNfc3RhdGUubXRsIiwic291cmNlIjoiZnVuIGlkKG46IGk2NCkgLT4gaTY0IHsgbiB9XG5cbmZ1biBtYWluKCkge1xuICAgIHZhciB0b3RhbCA6PSAwO1xuICAgIGxldCBhZGQgOj0gWyZ2YXIgdG90YWxdIHx4OiBpNjR8IHsgdG90YWwgKz0geDsgdG90YWwgfTtcbiAgICB2YXIgY291bnRlZCA6PSBpZCA+LT4gYWRkO1xuICAgIGFzc2VydChjb3VudGVkKDEpID09IDEpO1xuICAgIGFzc2VydChjb3VudGVkKDEpID09IDIpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvY29tcG9zaXRpb24vdjBfMTdfMF9jb21wb3NlX3Zhcl9vcGVyYW5kX2tlZXBzX2l0c19zdGF0ZS5tdGwiLCJuYW1lIjoidjBfMTdfMF9jb21wb3NlX3Zhcl9vcGVyYW5kX2tlZXBzX2l0c19zdGF0ZS5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDE5IiwiY29sIjpudWxsLCJjb250YWlucyI6InVzZSBvZiBtb3ZlZCB2YWx1ZSBgc3RlcGAiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJ2MF8xN18wX25lZ19jb21wb3NlX21vdmVzX2Ffbm9uX2NvcHlfb3BlcmFuZC5tdGwiLCJzb3VyY2UiOiJmdW4gaWQobjogaTY0KSAtPiBpNjQgeyBuIH1cblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IHMgOj0gXCJhXCIudG9fc3RyaW5nKCk7XG4gICAgbGV0IHN0ZXAgOj0gW3NdIHxuOiBpNjR8IHsgcy5sZW4oKSBhcyBpNjQgKyBuIH07XG4gICAgbGV0IGcgOj0gaWQgPi0+IHN0ZXA7XG4gICAgbGV0IGggOj0gc3RlcDtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL2NvbXBvc2l0aW9uL3YwXzE3XzBfbmVnX2NvbXBvc2VfbW92ZXNfYV9ub25fY29weV9vcGVyYW5kLm10bCIsIm5hbWUiOiJ2MF8xN18wX25lZ19jb21wb3NlX21vdmVzX2Ffbm9uX2NvcHlfb3BlcmFuZC5tdGwifQ=="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDE5IiwiY29sIjpudWxsLCJjb250YWlucyI6InVzZSBvZiBtb3ZlZCB2YWx1ZSBgZ2AiLCJsaW5lIjpudWxsLCJzdGF0dXMiOiJ0eXBlY2hlY2tfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJ2MF8xN18wX25lZ19jb21wb3NlX29uY2Vfb3BlcmFuZF9tYWtlc190aGVfY2hhaW5fb25jZS5tdGwiLCJzb3VyY2UiOiJmdW4gdGFrZShzOiBTdHJpbmcpIC0+IGk2NCB7IDEgfVxuZnVuIGlkKG46IGk2NCkgLT4gaTY0IHsgbiB9XG5cbmZ1biBtYWluKCkge1xuICAgIGxldCBzIDo9IFwiYVwiLnRvX3N0cmluZygpO1xuICAgIGxldCBmaXJzdCA6PSBbc10gfG46IGk2NHwgeyB0YWtlKHMpICsgbiB9O1xuICAgIGxldCBnIDo9IGlkID4tPiBmaXJzdDtcbiAgICBhc3NlcnQoZygxKSA9PSAyKTtcbiAgICBhc3NlcnQoZygxKSA9PSAyKTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNi4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvdHlwZWNoZWNraW5nL2NvbXBvc2l0aW9uL3YwXzE3XzBfbmVnX2NvbXBvc2Vfb25jZV9vcGVyYW5kX21ha2VzX3RoZV9jaGFpbl9vbmNlLm10bCIsIm5hbWUiOiJ2MF8xN18wX25lZ19jb21wb3NlX29uY2Vfb3BlcmFuZF9tYWtlc190aGVfY2hhaW5fb25jZS5tdGwifQ=="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.expressions.composition.legality-6}

A diagnostic arising from a stage's call is reported at that stage's operand.

<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

##### Dynamic Semantics {#spec.expressions.composition.dynamics-1}

Evaluate the operands once each, left to right, producing the closure's
captures, then create the closure. Applying the closure calls the operands in
order.

<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (3)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE3XzBfY29tcG9zZV9jaGFpbl9jYWxsc19lYWNoX3N0YWdlX2luX29yZGVyLm10bCIsInNvdXJjZSI6ImZ1biBpbmMoeDogaTY0KSAtPiBpNjQgeyB4ICsgMSB9XG5mdW4gZGJsKHg6IGk2NCkgLT4gaTY0IHsgeCAqIDIgfVxuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgdHdvIDo9IGluYyA+LT4gZGJsO1xuICAgIGFzc2VydCh0d28oMykgPT0gOCk7XG4gICAgYXNzZXJ0KHR3byg0KSA9PSAxMCk7XG4gICAgbGV0IHRocmVlIDo9IGluYyA+LT4gZGJsID4tPiBpbmM7XG4gICAgYXNzZXJ0KHRocmVlKDMpID09IDkpO1xuICAgIC8vIEEgbG9jYWwgdGhhdCBob2xkcyBhIGZ1bmN0aW9uIGlzIGFuIG9wZXJhbmQgdG9vLlxuICAgIGxldCB0cmlwbGUgOj0gfHg6IGk2NHwgeyB4ICogMyB9O1xuICAgIGxldCBtaXhlZCA6PSBpbmMgPi0+IHRyaXBsZTtcbiAgICBhc3NlcnQobWl4ZWQoMSkgPT0gNik7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9jb21wb3NpdGlvbi92MF8xN18wX2NvbXBvc2VfY2hhaW5fY2FsbHNfZWFjaF9zdGFnZV9pbl9vcmRlci5tdGwiLCJuYW1lIjoidjBfMTdfMF9jb21wb3NlX2NoYWluX2NhbGxzX2VhY2hfc3RhZ2VfaW5fb3JkZXIubXRsIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE3XzBfY29tcG9zZV9tb2R1bGVfbGV2ZWxfdmFsdWVfaXNfcmVhZF93aGVuX2J1aWx0Lm10bCIsInNvdXJjZSI6Ii8vIFJGQy0wMjczIHNlY3Rpb24gNDogYSBtb2R1bGUtbGV2ZWwgYGxldGAgb3IgYHZhcmAgaXMgYSB2YWx1ZSwgc28gaXQgaXMgcmVhZCB3aGVuIHRoZSBjaGFpbiBpcyBidWlsdCwgbm90IGJ5IG5hbWUgZWFjaFxuLy8gdGltZSB0aGUgY2hhaW4gaXMgYXBwbGllZC5cbmZ1biBkb3VibGUoeDogaTY0KSAtPiBpNjQgeyB4ICogMiB9XG5cbmxldCBpbmMgOj0gfHk6IGk2NHwgLT4gaTY0IHsgeSArIDEgfTtcblxuZnVuIG1haW4oKSB7XG4gICAgbGV0IGYgOj0gZG91YmxlID4tPiBpbmM7XG4gICAgYXNzZXJ0KGYoNSkgPT0gMTEpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvY29tcG9zaXRpb24vdjBfMTdfMF9jb21wb3NlX21vZHVsZV9sZXZlbF92YWx1ZV9pc19yZWFkX3doZW5fYnVpbHQubXRsIiwibmFtZSI6InYwXzE3XzBfY29tcG9zZV9tb2R1bGVfbGV2ZWxfdmFsdWVfaXNfcmVhZF93aGVuX2J1aWx0Lm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE3XzBfY29tcG9zZV9vcGVyYW5kX3RoYXRfaXNfYV9jYWxsX2lzX2V2YWx1YXRlZF9vbmNlX3doZW5fYnVpbHQubXRsIiwic291cmNlIjoiLy8gUkZDLTAyNTggc2VjdGlvbiAzIC8gUkZDLTAyNzMgc2VjdGlvbiA0OiBhbiBvcGVyYW5kIHRoYXQgaXMgbm90IGEgbmFtZSBpcyBldmFsdWF0ZWQgb25jZSwgd2hlbiB0aGUgY2hhaW4gaXMgYnVpbHQsIGluXG4vLyB0aGUgb3JkZXIgd3JpdHRlbi4gQXBwbHlpbmcgdGhlIGNoYWluIGNhbGxzIHRoZSB2YWx1ZSBpdCBwcm9kdWNlZCBhbmQgbmV2ZXIgZXZhbHVhdGVzIHRoZSBvcGVyYW5kIGFnYWluLlxuZnVuIGRvdWJsZSh4OiBpNjQpIC0+IGk2NCB7IHggKiAyIH1cblxuZnVuIGFkZGVyKGJ1aWx0OiAmdmFyIGk2NCwgbjogaTY0KSAtPiBmdW4oaTY0KTogaTY0IHtcbiAgICAqYnVpbHQgPSAqYnVpbHQgKyAxO1xuICAgIHJldHVybiBbbl0gfHg6IGk2NHwgLT4gaTY0IHsgeCArIG4gfTtcbn1cblxuZnVuIG1haW4oKSB7XG4gICAgdmFyIGJ1aWx0IDo9IDA7XG4gICAgbGV0IGYgOj0gZG91YmxlID4tPiBhZGRlcigmdmFyIGJ1aWx0LCAxMCk7XG4gICAgYXNzZXJ0KGJ1aWx0ID09IDEpO1xuICAgIGFzc2VydChmKDEpID09IDEyKTtcbiAgICBhc3NlcnQoZigyKSA9PSAxNCk7XG4gICAgYXNzZXJ0KGJ1aWx0ID09IDEpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE2LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvY29tcG9zaXRpb24vdjBfMTdfMF9jb21wb3NlX29wZXJhbmRfdGhhdF9pc19hX2NhbGxfaXNfZXZhbHVhdGVkX29uY2Vfd2hlbl9idWlsdC5tdGwiLCJuYW1lIjoidjBfMTdfMF9jb21wb3NlX29wZXJhbmRfdGhhdF9pc19hX2NhbGxfaXNfZXZhbHVhdGVkX29uY2Vfd2hlbl9idWlsdC5tdGwifQ=="></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Dynamic Semantics {#spec.expressions.composition.dynamics-2}

A `?` on a stage exits the closure with the failure, converted as for any `?`
in a closure, and no later stage is called.

<!-- rfc.py:last_reviewed 13b4af330b7ef0e1289a3b6ab377c006ec89b613 -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE3XzBfY29tcG9zZV9xdWVzdGlvbl9yZXR1cm5zX2Zyb21fdGhlX2NoYWluLm10bCIsInNvdXJjZSI6ImZ1biBwb3NpdGl2ZShuOiBpNjQpIC0+IE9wdGlvbjxpNjQ+IHtcbiAgICBpZiAobiA+IDApIHsgU29tZSh2YWx1ZSA9IG4pIH0gZWxzZSB7IE5vbmUgfVxufVxuZnVuIG5leHQobjogaTY0KSAtPiBPcHRpb248aTY0PiB7IFNvbWUodmFsdWUgPSBuICsgMSkgfVxuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgZiA6PSBwb3NpdGl2ZT8gPi0+IG5leHQ7XG4gICAgYXNzZXJ0KGYoMykudW53cmFwX29yKDApID09IDQpO1xuICAgIGFzc2VydChmKC0xKS51bndyYXBfb3IoNykgPT0gNyk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTYuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9jb21wb3NpdGlvbi92MF8xN18wX2NvbXBvc2VfcXVlc3Rpb25fcmV0dXJuc19mcm9tX3RoZV9jaGFpbi5tdGwiLCJuYW1lIjoidjBfMTdfMF9jb21wb3NlX3F1ZXN0aW9uX3JldHVybnNfZnJvbV90aGVfY2hhaW4ubXRsIn0="></details>
<!-- rfc.py:fixtures:end -->

</details>
