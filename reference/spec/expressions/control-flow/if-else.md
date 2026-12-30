---
sidebar_position: 7
---

# If / Else

> **Pending** metel-core#2586 the current parser rejects branches of mixed style and checks dangling `else` only for an `if` directly in the branch.

```metel
fun main() -> i64 {
    let condition := false;
    let other := true;
    if (condition) {
        return 1;
    } else if (other) {
        return 2;
    } else {
        return 3;
    }
}
```

`if` is also an expression ([both branches must produce the same type](#spec.expressions.control-flow.if-else.legality-3)):

```metel
fun main() -> i64 {
    let x := 1;
    let label := if (x > 0) { "positive" } else { "non-positive" };
    return label.len();
}
```

**Braceless bodies.** A single expression may be used as the branch body without braces:

```metel
fun print_state() { }

fun main() -> i64 {
    let debug := true;
    let flag := false;
    let value_a := 10;
    let value_b := 20;
    if (debug) print_state();
    let x := if (flag) value_a else value_b;
    return x;
}
```

The braceless form desugars to a single-expression block, as every [body](index.md#bodies) does. Branches
are bodies, so they follow the rules of bodies, and three rules are particular to `if`:

1. **Arm styles may differ.** [The `then` and `else` arms may be braced or braceless independently](#spec.expressions.control-flow.if-else.legality-5).
2. **Dangling-else is forbidden.** [A braceless `then` branch must not contain an `if`–`else` outside delimiters](#spec.expressions.control-flow.if-else.legality-4). Use braces or parentheses to resolve the ambiguity.
   ```metel
   fun main() -> i64 {
       let a := true;
       let b := false;
       if (a) if (b) { return 1; }
       if (a) { if (b) { return 2; } else { return 3; } }
       return 4;
   }
   ```
   <!-- doc-example: expect-fail reason="demonstrates the forbidden dangling-else case -- the parse error is the point" -->
   ```metel
   fun main() {
       let a := true;
       let b := false;
       if (a) if (b) { return; } else { return; }
   }
   ```
3. **No semicolon between braceless arms.** Write `if (c) a else b;`, not `if (c) a; else b;` — the `;` terminates the statement before the `else`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.expressions.control-flow.if-else.legality-1}

An `if` branch may be a single braceless expression.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 text=e48e8201cf4f -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0022](../../../../rfcs/4-implemented/rfc-0022-braceless-if-body-syntax.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6IjQ3X2JyYWNlbGVzc19pZi5tdGwiLCJzb3VyY2UiOiIvLyBCcmFjZWxlc3MgaWYgYm9keSBzeW50YXggKFJGQy0wMDIyKS5cblxuZnVuIG1haW4oKSB7XG4gICAgLy8gQnJhY2VsZXNzIGlmIGluIHN0YXRlbWVudCBwb3NpdGlvbiAobm8gZWxzZSkuXG4gICAgdmFyIHggOj0gMDtcbiAgICBpZiAodHJ1ZSkgeyB4ID0gMTsgfTtcbiAgICBhc3NlcnQoeCA9PSAxKTtcblxuICAgIC8vIEJyYWNlbGVzcyBpZiBcdTIwMTQgY29uZGl0aW9uIGZhbHNlLCBib2R5IG5vdCBleGVjdXRlZC5cbiAgICBpZiAoZmFsc2UpIHsgeCA9IDk5OyB9O1xuICAgIGFzc2VydCh4ID09IDEpO1xuXG4gICAgLy8gQnJhY2VsZXNzIGlmXHUyMDEzZWxzZSBpbiBleHByZXNzaW9uIHBvc2l0aW9uLlxuICAgIGxldCBhIDo9IGlmICh0cnVlKSAxMCBlbHNlIDIwO1xuICAgIGFzc2VydChhID09IDEwKTtcblxuICAgIGxldCBiIDo9IGlmIChmYWxzZSkgMTAgZWxzZSAyMDtcbiAgICBhc3NlcnQoYiA9PSAyMCk7XG5cbiAgICAvLyBOZXN0ZWQgYnJhY2VsZXNzOiBpbm5lciBpZiBoYXMgbm8gZWxzZSBcdTIwMTQgb2suXG4gICAgdmFyIGZsYWcgOj0gZmFsc2U7XG4gICAgaWYgKHRydWUpIGlmICh0cnVlKSB7IGZsYWcgPSB0cnVlOyB9O1xuICAgIGFzc2VydChmbGFnKTtcblxuICAgIC8vIEJyYWNlbGVzcyBpZlx1MjAxM2Vsc2UgdXNlZCBhcyBhIGZ1bmN0aW9uIGFyZ3VtZW50LlxuICAgIGFzc2VydCgoaWYgKHRydWUpIDcgZWxzZSA4KSA9PSA3KTtcblxuICAgIC8vIEJyYWNlbGVzcyBpZiBpbiBhIGxvb3AuXG4gICAgdmFyIHN1bSA6PSAwO1xuICAgIHZhciBpIDo9IDA7XG4gICAgd2hpbGUgKGkgPCA1KSB7XG4gICAgICAgIGlmIChpICUgMiA9PSAwKSB7IHN1bSA9IHN1bSArIGk7IH07XG4gICAgICAgIGkgPSBpICsgMTtcbiAgICB9XG4gICAgYXNzZXJ0KHN1bSA9PSA2KTsgIC8vIDAgKyAyICsgNFxuXG4gICAgLy8gQnJhY2VsZXNzIGVsc2UtaWYgY2hhaW4uXG4gICAgbGV0IHYgOj0gMjtcbiAgICBsZXQgbGFiZWwgOj0gaWYgKHYgPT0gMSkgMTAwIGVsc2UgaWYgKHYgPT0gMikgMjAwIGVsc2UgMzAwO1xuICAgIGFzc2VydChsYWJlbCA9PSAyMDApO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvY29udHJvbF9mbG93LzQ3X2JyYWNlbGVzc19pZi5tdGwiLCJuYW1lIjoiNDdfYnJhY2VsZXNzX2lmLm10bCJ9"></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.expressions.control-flow.if-else.legality-2}

A braceless `if` without `else` has type `Unit` and may occur wherever a `Unit`-typed
expression is accepted.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 text=00c10b1dab4c -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0022](../../../../rfcs/4-implemented/rfc-0022-braceless-if-body-syntax.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Ijg4X2JyYWNlbGVzc19pZl9ub19lbHNlX2luX2V4cHJlc3Npb25fcG9zaXRpb24ubXRsIiwic291cmNlIjoiLy8gUkZDLTAwMjIgXHUwMGE3MiAoY29ycmVjdGVkIG1ldGVsLWNvcmUjNzUwKTogYSBicmFjZWxlc3MgYGlmYCB3aXRoIG5vIGBlbHNlYCBoYXNcbi8vIHR5cGUgVW5pdCwgYW5kIGlzIG5vdCByZXN0cmljdGVkIHRvIHN0YXRlbWVudCBwb3NpdGlvbiAtLSBpdCdzIHVzYWJsZVxuLy8gYW55d2hlcmUgYSBVbml0LXR5cGVkIGV4cHJlc3Npb24gaXMsIGluY2x1ZGluZyBhIGBsZXRgIGJpbmRpbmcnc1xuLy8gaW5pdGlhbGl6ZXIuXG5mdW4gbWFpbigpIHtcbiAgICB2YXIgY2FsbHMgOj0gMDtcbiAgICBsZXQgY2FsbHNfcmVmOiAmdmFyIGk2NCA6PSAmdmFyIGNhbGxzO1xuICAgIGxldCB2YWx1ZSA6PSBpZiAodHJ1ZSkgeyAqY2FsbHNfcmVmICs9IDE7IH07XG4gICAgYXNzZXJ0KGNhbGxzID09IDEpO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvY29udHJvbF9mbG93Lzg4X2JyYWNlbGVzc19pZl9ub19lbHNlX2luX2V4cHJlc3Npb25fcG9zaXRpb24ubXRsIiwibmFtZSI6Ijg4X2JyYWNlbGVzc19pZl9ub19lbHNlX2luX2V4cHJlc3Npb25fcG9zaXRpb24ubXRsIn0="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.expressions.control-flow.if-else.legality-3}

A braceless `if`-`else` is an expression when its two branches have the same type.

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 text=e27572e91630 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0022](../../../../rfcs/4-implemented/rfc-0022-braceless-if-body-syntax.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6IjQ3X2JyYWNlbGVzc19pZi5tdGwiLCJzb3VyY2UiOiIvLyBCcmFjZWxlc3MgaWYgYm9keSBzeW50YXggKFJGQy0wMDIyKS5cblxuZnVuIG1haW4oKSB7XG4gICAgLy8gQnJhY2VsZXNzIGlmIGluIHN0YXRlbWVudCBwb3NpdGlvbiAobm8gZWxzZSkuXG4gICAgdmFyIHggOj0gMDtcbiAgICBpZiAodHJ1ZSkgeyB4ID0gMTsgfTtcbiAgICBhc3NlcnQoeCA9PSAxKTtcblxuICAgIC8vIEJyYWNlbGVzcyBpZiBcdTIwMTQgY29uZGl0aW9uIGZhbHNlLCBib2R5IG5vdCBleGVjdXRlZC5cbiAgICBpZiAoZmFsc2UpIHsgeCA9IDk5OyB9O1xuICAgIGFzc2VydCh4ID09IDEpO1xuXG4gICAgLy8gQnJhY2VsZXNzIGlmXHUyMDEzZWxzZSBpbiBleHByZXNzaW9uIHBvc2l0aW9uLlxuICAgIGxldCBhIDo9IGlmICh0cnVlKSAxMCBlbHNlIDIwO1xuICAgIGFzc2VydChhID09IDEwKTtcblxuICAgIGxldCBiIDo9IGlmIChmYWxzZSkgMTAgZWxzZSAyMDtcbiAgICBhc3NlcnQoYiA9PSAyMCk7XG5cbiAgICAvLyBOZXN0ZWQgYnJhY2VsZXNzOiBpbm5lciBpZiBoYXMgbm8gZWxzZSBcdTIwMTQgb2suXG4gICAgdmFyIGZsYWcgOj0gZmFsc2U7XG4gICAgaWYgKHRydWUpIGlmICh0cnVlKSB7IGZsYWcgPSB0cnVlOyB9O1xuICAgIGFzc2VydChmbGFnKTtcblxuICAgIC8vIEJyYWNlbGVzcyBpZlx1MjAxM2Vsc2UgdXNlZCBhcyBhIGZ1bmN0aW9uIGFyZ3VtZW50LlxuICAgIGFzc2VydCgoaWYgKHRydWUpIDcgZWxzZSA4KSA9PSA3KTtcblxuICAgIC8vIEJyYWNlbGVzcyBpZiBpbiBhIGxvb3AuXG4gICAgdmFyIHN1bSA6PSAwO1xuICAgIHZhciBpIDo9IDA7XG4gICAgd2hpbGUgKGkgPCA1KSB7XG4gICAgICAgIGlmIChpICUgMiA9PSAwKSB7IHN1bSA9IHN1bSArIGk7IH07XG4gICAgICAgIGkgPSBpICsgMTtcbiAgICB9XG4gICAgYXNzZXJ0KHN1bSA9PSA2KTsgIC8vIDAgKyAyICsgNFxuXG4gICAgLy8gQnJhY2VsZXNzIGVsc2UtaWYgY2hhaW4uXG4gICAgbGV0IHYgOj0gMjtcbiAgICBsZXQgbGFiZWwgOj0gaWYgKHYgPT0gMSkgMTAwIGVsc2UgaWYgKHYgPT0gMikgMjAwIGVsc2UgMzAwO1xuICAgIGFzc2VydChsYWJlbCA9PSAyMDApO1xufVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9ldmFsdWF0b3IvY29udHJvbF9mbG93LzQ3X2JyYWNlbGVzc19pZi5tdGwiLCJuYW1lIjoiNDdfYnJhY2VsZXNzX2lmLm10bCJ9"></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.expressions.control-flow.if-else.legality-4}

A braceless `then` branch may not contain an `if` that has an `else`, outside
[delimiters](index.md#spec.expressions.control-flow.bodies.legality-3), whether or not the
outer `if` has an `else` of its own: `if (a) if (b) f() else g();`,
`if (a) n = if (b) 1 else 2;` and `if (a) return if (b) 1 else 2;` are errors, while
`if (a) { if (b) f() else g() }`, `if (a) n = (if (b) 1 else 2);`, an `else if` chain
and an `if`-`else` in an `else` branch are not. The rule is checked on the branch's
tokens, so how an `else` would attach plays no part.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2586" reason="Block expressions and expression bodies are not yet implemented in the parser." -->

<!-- rfc.py:last_reviewed bf77d73d6c06ca4c90693d8c4b7229b340353485 text=f7b1f00dd255 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0022](../../../../rfcs/4-implemented/rfc-0022-braceless-if-body-syntax.md), [rfc-0306](../../../../rfcs/3-integrated/rfc-0306-block-expressions-and-expression-bodies.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2586: Block expressions and expression bodies are not yet implemented in the parser._</span>
<!-- rfc.py:exemption:rendered:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6ImJyYWNlbGVzcyBpZiBib2R5IG1heSBub3QgY29udGFpbiBhbiBpZlx1MjAxM2Vsc2UgZXhwcmVzc2lvbiIsImxpbmUiOm51bGwsInN0YXR1cyI6InBhcnNlX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibmVnXzE5X2JyYWNlbGVzc19pZl9kYW5nbGluZ19lbHNlLm10bCIsInNvdXJjZSI6Ii8vIFBBUlNFX0VSUk9SW2JyYWNlbGVzcyBpZiBib2R5IG1heSBub3QgY29udGFpbiBhbiBpZlx1MjAxM2Vsc2UgZXhwcmVzc2lvbl1cbi8vIE91dGVyIGJvZHkgaXMgYnJhY2VsZXNzIGFuZCBjb250YWlucyBhbiBpbm5lciBpZlx1MjAxM2Vsc2UgXHUyMDE0IGRhbmdsaW5nLWVsc2UgYW1iaWd1aXR5LlxuZnVuIG1haW4oKSB7XG4gICAgaWYgKHRydWUpIGlmIChmYWxzZSkgMSBlbHNlIDI7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9jb250cm9sX2Zsb3cvbmVnXzE5X2JyYWNlbGVzc19pZl9kYW5nbGluZ19lbHNlLm10bCIsIm5hbWUiOiJuZWdfMTlfYnJhY2VsZXNzX2lmX2RhbmdsaW5nX2Vsc2UubXRsIn0="></details>
<p class="rigor-backlink"><em>Not run yet</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoicGFyc2VfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJuZWdfZGFuZ2xpbmdfZWxzZV9pbnNpZGVfYV9icmFjZWxlc3NfYnJhbmNoLm10bCIsInNvdXJjZSI6Ii8vIEEgYnJhY2VsZXNzIHRoZW4gYnJhbmNoIG1heSBub3QgY29udGFpbiBhbiBpZi1lbHNlIG91dHNpZGUgZGVsaW1pdGVycywgYXQgYW55IGRlcHRoLlxuZnVuIG1haW4oKSB7XG4gICAgdmFyIG4gOj0gMDtcbiAgICBpZiAodHJ1ZSkgbiA9IGlmIChmYWxzZSkgMSBlbHNlIDI7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9jb250cm9sX2Zsb3cvbmVnX2RhbmdsaW5nX2Vsc2VfaW5zaWRlX2FfYnJhY2VsZXNzX2JyYW5jaC5tdGwiLCJuYW1lIjoibmVnX2RhbmdsaW5nX2Vsc2VfaW5zaWRlX2FfYnJhY2VsZXNzX2JyYW5jaC5tdGwifQ=="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.expressions.control-flow.if-else.legality-5}

The `then` and `else` branches of an `if`-`else` may use different body styles: one may
be braced and the other braceless, as in `if (c) { let t := f(); t + 1 } else 0`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2586" reason="Block expressions and expression bodies are not yet implemented in the parser." -->

<!-- rfc.py:last_reviewed bf77d73d6c06ca4c90693d8c4b7229b340353485 text=246e5f7add06 -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2586: Block expressions and expression bodies are not yet implemented in the parser._</span>
<!-- rfc.py:exemption:rendered:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Not run yet</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6ImJyYWNlbGVzc19pZl9taXhlZF9hcm1zLm10bCIsInNvdXJjZSI6Ii8vIFRoZSB0d28gYnJhbmNoZXMgb2YgYW4gaWYtZWxzZSBtYXkgdXNlIGRpZmZlcmVudCBib2R5IHN0eWxlcy5cbmZ1biBtYWluKCkge1xuICAgIGxldCB4IDo9IGlmICh0cnVlKSB7IDEgfSBlbHNlIDI7XG4gICAgbGV0IHkgOj0gaWYgKGZhbHNlKSAxIGVsc2UgeyBsZXQgdCA6PSAyOyB0IH07XG4gICAgYXNzZXJ0KHggPT0gMSk7XG4gICAgYXNzZXJ0KHkgPT0gMik7XG59XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9jb250cm9sX2Zsb3cvYnJhY2VsZXNzX2lmX21peGVkX2FybXMubXRsIiwibmFtZSI6ImJyYWNlbGVzc19pZl9taXhlZF9hcm1zLm10bCJ9"></details>
<!-- rfc.py:fixtures:end -->

</details>
