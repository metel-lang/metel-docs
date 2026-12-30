---
sidebar_position: 6
---

# Control Flow

> **Pending** metel-core#2586 the current parser does not accept a block as an expression or a braceless loop or closure body.

## While

```metel
fun main() -> i64 {
    var n := 3;
    var total := 0;
    while (n > 0) {
        total += n;
        n -= 1;
    }
    return total;
}
```

## Loop

[`loop` creates an infinite loop](../../types/never/return-type.md#spec.types.never-type.dynamics-1). It is the only loop form that can produce a value:

```metel
fun main() -> i64 {
    let result := loop {
        break 42;
    };
    return result;
}
```

**Typing rules:**

- `loop { break expr; }` has type `T` where `expr: T`. All `break` arms must produce the same type; a `break` expression is [typechecked against its enclosing loop value type](../../types/type-inference.md#spec.types.type-inference.legality-2).
- `loop { }` — a loop with no reachable `break` — has type `!` (Never). See [Never Type](../../types/never/index.md).

## Blocks

[A block `{ … }` is an expression](#spec.expressions.control-flow.blocks.legality-1). Its value is its tail expression,
or `()` without one, and its bindings end at its closing brace.

<!-- doc-example: skip reason="new body syntax, not yet implemented in the parser" -->
```metel
fun area(w: i64, h: i64) -> i64 {
    let a := { let s := w * h; s };
    a
}
```

[A block, `if`, `match` or `loop` that begins a statement ends that statement](#spec.expressions.control-flow.blocks.legality-2). To continue it as a larger expression,
group it: `({ f })()`, `({ 1 }) + 2`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.expressions.control-flow.blocks.legality-1}

A block is a primary expression. Its value is its tail expression, or `()` when it has none, and its type is that
value's type. Its bindings end at its closing brace, in the drop order of any block.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2586" reason="Block expressions and expression bodies are not yet implemented in the parser." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0306](../../../../rfcs/3-integrated/rfc-0306-block-expressions-and-expression-bodies.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2586: Block expressions and expression bodies are not yet implemented in the parser._</span>
<!-- rfc.py:exemption:rendered:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Not run yet</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6ImJsb2NrX2V4cHJlc3Npb25zX3lpZWxkX3RoZWlyX3RhaWwubXRsIiwic291cmNlIjoiLy8gQSBibG9jayBpcyBhbiBleHByZXNzaW9uOiBpdHMgdmFsdWUgaXMgaXRzIHRhaWwsIG9yICgpIHdpdGhvdXQgb25lLCBhbmQgaXRzIGJpbmRpbmdzIGVuZCBhdCBpdHMgYnJhY2UuXG5mdW4gbWFpbigpIHtcbiAgICBsZXQgYSA6PSB7IGxldCBzIDo9IDIgKiAzOyBzIH07XG4gICAgbGV0IHU6ICgpIDo9IHsgbGV0IF90IDo9IDE7IH07XG4gICAgbGV0IGIgOj0gKHsgNCB9KSArIDE7XG4gICAgYXNzZXJ0KGEgPT0gNik7XG4gICAgYXNzZXJ0KGIgPT0gNSk7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9jb250cm9sX2Zsb3cvYmxvY2tfZXhwcmVzc2lvbnNfeWllbGRfdGhlaXJfdGFpbC5tdGwiLCJuYW1lIjoiYmxvY2tfZXhwcmVzc2lvbnNfeWllbGRfdGhlaXJfdGFpbC5tdGwifQ=="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.expressions.control-flow.blocks.legality-2}

A block, `if`, `match` or `loop` that begins a statement is the whole statement, unless it is the last item before the
enclosing `}` with no `;`, where it is the block's tail. A statement may leave out its `;` only when its last token is
`}`: a block, every `match`, and an `if` or loop whose last body is braced. A written `;` always ends the statement. A
block-like statement is followed by a new statement; where the next tokens cannot begin one, as with `.len()`, `+ 1`,
`as T` or `: T`, it is an error whose fix is to group the expression.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2586" reason="Block expressions and expression bodies are not yet implemented in the parser." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2586: Block expressions and expression bodies are not yet implemented in the parser._</span>
<!-- rfc.py:exemption:rendered:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Not run yet</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoicGFyc2VfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJuZWdfYV9ibG9ja19zdGF0ZW1lbnRfaXNfbm90X2NvbnRpbnVlZC5tdGwiLCJzb3VyY2UiOiIvLyBBIGJsb2NrIHRoYXQgYmVnaW5zIGEgc3RhdGVtZW50IGVuZHMgaXQsIHNvIGAubGVuKClgIGNhbm5vdCBjb250aW51ZSBpdDsgdGhlIGZpeCBpcyB0byBncm91cCBpdC5cbmZ1biBtYWluKCkge1xuICAgIHsgXCJhYmNcIiB9LmxlbigpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvY29udHJvbF9mbG93L25lZ19hX2Jsb2NrX3N0YXRlbWVudF9pc19ub3RfY29udGludWVkLm10bCIsIm5hbWUiOiJuZWdfYV9ibG9ja19zdGF0ZW1lbnRfaXNfbm90X2NvbnRpbnVlZC5tdGwifQ=="></details>
<!-- rfc.py:fixtures:end -->

</details>

## Bodies

The body of `while`, `for`, `for … in` and `loop`, each branch of an `if`, a match arm, and a closure without a return
annotation is a **body**: [a block, or a single braceless expression, an assignment included](#spec.expressions.control-flow.bodies.legality-1).
[A braceless body extends as far to the right as possible](#spec.expressions.control-flow.bodies.legality-2).

<!-- doc-example: skip reason="new body syntax, not yet implemented in the parser" -->
```metel
fun main() {
    var n := 3;
    var total := 0;
    while (n > 0) n -= 1;
    for (x in [1, 2, 3]) total += x;
    let doubled := [1, 2, 3].map(|x| x * 2);
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.expressions.control-flow.bodies.legality-1}

A body is a block or a statement expression. A braceless body means a block: a value expression `e` is the block
`{ e }` with `e` as its tail, and an assignment `a = v`, plain or compound, is the block `{ a = v; }`, whose value is
`()`. The body of a statement loop, `while`, `for` or `for … in`, takes its own `;` when it is braceless; `loop` is an
expression, and leaves a following `;` to its context. A closure with a return annotation takes a block.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2586" reason="Block expressions and expression bodies are not yet implemented in the parser." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0306](../../../../rfcs/3-integrated/rfc-0306-block-expressions-and-expression-bodies.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2586: Block expressions and expression bodies are not yet implemented in the parser._</span>
<!-- rfc.py:exemption:rendered:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Not run yet</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6ImJyYWNlbGVzc19sb29wX2Nsb3N1cmVfYW5kX2Fzc2lnbm1lbnRfYm9kaWVzLm10bCIsInNvdXJjZSI6Ii8vIExvb3AgYm9kaWVzLCBjbG9zdXJlcyB3aXRob3V0IGEgcmV0dXJuIGFubm90YXRpb24gYW5kIGlmIGJyYW5jaGVzIHRha2UgYSBicmFjZWxlc3MgYm9keSwgYW4gYXNzaWdubWVudCBpbmNsdWRlZC5cbmZ1biBtYWluKCkge1xuICAgIHZhciBuIDo9IDM7XG4gICAgdmFyIHRvdGFsIDo9IDA7XG4gICAgd2hpbGUgKG4gPiAwKSBuIC09IDE7XG4gICAgZm9yICh4IGluIFsxLCAyLCAzXSkgdG90YWwgKz0geDtcbiAgICB2YXIgbGFzdCA6PSAwO1xuICAgIGxldCBzZXQgOj0gfHY6IGk2NHwgbGFzdCA9IHY7XG4gICAgc2V0KDcpO1xuICAgIGxldCBkb3VibGVkIDo9IHx4OiBpNjR8IHggKiAyO1xuICAgIGFzc2VydChuID09IDApO1xuICAgIGFzc2VydCh0b3RhbCA9PSA2KTtcbiAgICBhc3NlcnQobGFzdCA9PSA3KTtcbiAgICBhc3NlcnQoZG91YmxlZCg0KSA9PSA4KTtcbn1cbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvZXZhbHVhdG9yL2NvbnRyb2xfZmxvdy9icmFjZWxlc3NfbG9vcF9jbG9zdXJlX2FuZF9hc3NpZ25tZW50X2JvZGllcy5tdGwiLCJuYW1lIjoiYnJhY2VsZXNzX2xvb3BfY2xvc3VyZV9hbmRfYXNzaWdubWVudF9ib2RpZXMubXRsIn0="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.expressions.control-flow.bodies.legality-2}

A braceless body extends as far to the right as possible. It ends at `,`, `)`, `]`, `}`, `;`, or `else` for an `if`
branch. A body that begins with `{` is that block, so a block-headed expression used as a body is grouped:
`_ => ({ f }()),`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2586" reason="Block expressions and expression bodies are not yet implemented in the parser." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2586: Block expressions and expression bodies are not yet implemented in the parser._</span>
<!-- rfc.py:exemption:rendered:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Not run yet</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6ImFfYnJhY2VsZXNzX2JvZHlfZXh0ZW5kc190b19pdHNfZGVsaW1pdGVyLm10bCIsInNvdXJjZSI6Ii8vIEEgYnJhY2VsZXNzIGJvZHkgdGFrZXMgdGhlIHJlc3Qgb2YgdGhlIGV4cHJlc3Npb24gdXAgdG8gYSBjbG9zaW5nIGRlbGltaXRlciwgYSBjb21tYSwgYSBzZW1pY29sb24gb3IgZWxzZS5cbmZ1biBtYWluKCkge1xuICAgIGxldCBmIDo9IHx4OiBpNjR8IHggKyAxICogMjtcbiAgICBsZXQgZyA6PSAofHg6IGk2NHwgeCkgKDUpO1xuICAgIGxldCB2IDo9IGlmICh0cnVlKSAxICsgMSBlbHNlIDA7XG4gICAgYXNzZXJ0KGYoMSkgPT0gMyk7XG4gICAgYXNzZXJ0KGcgPT0gNSk7XG4gICAgYXNzZXJ0KHYgPT0gMik7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9jb250cm9sX2Zsb3cvYV9icmFjZWxlc3NfYm9keV9leHRlbmRzX3RvX2l0c19kZWxpbWl0ZXIubXRsIiwibmFtZSI6ImFfYnJhY2VsZXNzX2JvZHlfZXh0ZW5kc190b19pdHNfZGVsaW1pdGVyLm10bCJ9"></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.expressions.control-flow.bodies.legality-3}

A token is **inside delimiters** when it is within `( )`, `[ ]` (an array, an index or a capture list), `{ }` (a block,
a `match`, a struct literal), `.{ }`, an argument list, or a string interpolation `${ }`. The delimiters are those of
the parse: a closure's parameter list `|…|` and the type arguments `::<…>` are delimited spans, and a `<` or `>` that is
a comparison delimits nothing. A rule about what lies **outside delimiters** is checked on those tokens.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2586" reason="Block expressions and expression bodies are not yet implemented in the parser." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2586: Block expressions and expression bodies are not yet implemented in the parser._</span>
<!-- rfc.py:exemption:rendered:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Not run yet</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6ImFfYnJhY2VsZXNzX2JvZHlfZXh0ZW5kc190b19pdHNfZGVsaW1pdGVyLm10bCIsInNvdXJjZSI6Ii8vIEEgYnJhY2VsZXNzIGJvZHkgdGFrZXMgdGhlIHJlc3Qgb2YgdGhlIGV4cHJlc3Npb24gdXAgdG8gYSBjbG9zaW5nIGRlbGltaXRlciwgYSBjb21tYSwgYSBzZW1pY29sb24gb3IgZWxzZS5cbmZ1biBtYWluKCkge1xuICAgIGxldCBmIDo9IHx4OiBpNjR8IHggKyAxICogMjtcbiAgICBsZXQgZyA6PSAofHg6IGk2NHwgeCkgKDUpO1xuICAgIGxldCB2IDo9IGlmICh0cnVlKSAxICsgMSBlbHNlIDA7XG4gICAgYXNzZXJ0KGYoMSkgPT0gMyk7XG4gICAgYXNzZXJ0KGcgPT0gNSk7XG4gICAgYXNzZXJ0KHYgPT0gMik7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9jb250cm9sX2Zsb3cvYV9icmFjZWxlc3NfYm9keV9leHRlbmRzX3RvX2l0c19kZWxpbWl0ZXIubXRsIiwibmFtZSI6ImFfYnJhY2VsZXNzX2JvZHlfZXh0ZW5kc190b19pdHNfZGVsaW1pdGVyLm10bCJ9"></details>
<!-- rfc.py:fixtures:end -->

</details>

