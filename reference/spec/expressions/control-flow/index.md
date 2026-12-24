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

##### Legality Rule {#spec.expressions.control-flow.bodies.legality-2}

A braceless body extends as far to the right as possible. It ends at `,`, `)`, `]`, `}`, `;`, or `else` for an `if`
branch. A body that begins with `{` is that block, so a block-headed expression used as a body is grouped:
`_ => ({ f }()),`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2586" reason="Block expressions and expression bodies are not yet implemented in the parser." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2586: Block expressions and expression bodies are not yet implemented in the parser._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.expressions.control-flow.bodies.legality-3}

A token is **inside delimiters** when it is within `( )`, `[ ]` (an array, an index or a capture list), `{ }` (a block,
a `match`, a struct literal), `.{ }`, an argument list, or a string interpolation `${ }`. The delimiters are those of
the parse: a closure's parameter list `|…|` and the type arguments `::<…>` are delimited spans, and a `<` or `>` that is
a comparison delimits nothing. A rule about what lies **outside delimiters** is checked on those tokens.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2586" reason="Block expressions and expression bodies are not yet implemented in the parser." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2586: Block expressions and expression bodies are not yet implemented in the parser._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

