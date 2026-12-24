---
id: rfc-0306
title: "Block Expressions and Expression Bodies"
date: '2026-12-24'
status: draft
bucket: core
---

> **Draft (2026-12-24, language owner).** The design choices below were made by the language owner in discussion on
> 2026-12-24: mixed `if` branches allowed, a closure with a return annotation keeps its block, `fun` takes a braceless
> body after `:=` as a grammar rule, and literals and tuples count as braceless.

## Summary

1. **A block is an expression.** `let x := { let y := f(); y + 1 };` is valid, and a bare block is a statement.
2. **Every body takes an expression.** `while`, `for`, `for … in`, `loop`, closures without a return annotation, and
   both branches of `if`/`else` accept a single expression or statement-shaped expression in place of a block, with
   a block being one such expression.
3. **A `fun` takes a braceless body after `:=`.** `fun double(x: i64) -> i64 := x * 2;`. A body with a block, a
   `match` or a braced branch is written as a block body, so each body has one spelling.

This amends RFC-0022 (its rule 5 is removed, and its other rules are read as instances of the general rule) and
RFC-0154 (closure bodies are no longer block-only). It changes no semantics: every new form means what the braced form
means today.

---

## Motivation

Short bodies need braces today everywhere except `if` and `match` arms:

```metel
while (n > 0) { n -= 1; }
xs.map(|x| { x * 2 })
fun double(x: i64) -> i64 { x * 2 }
let area := { let w := r.w; w * r.h };     // a parse error: a block is not an expression
```

RFC-0022 already lets an `if` branch be a bare expression, by wrapping it in a synthetic block. The spec already calls
a bare `{ … }` "a block expression" (`spec.functions.closures.legality-2`), but the grammar has no such production, so
`let x := { … }` is rejected (P0001, "expected primary_expr"). Each construct has its own rule. This RFC replaces them
with one: a block is an expression, and a body is an expression.

Probed on the current interpreter (2026-12-24): a block expression, a bare block statement, `while (c) n -= 1;`,
`|x: i64| x + 1` and a mixed `if (c) { 1 } else 2` are all rejected.

---

## Design

### 1. Block expressions

```
PrimaryExpression → … | Block
BlockItem         → … | Block ";"?        // a block in statement position
```

A block's value is its tail expression, or `()` without one. Its bindings end at its closing brace, with the drop order
of any block (`spec.ownership.drop-order`). Nothing else changes: a block that is the body of an `if` or a loop today is
the same block.

A `{` that begins an expression is free in Metel's grammar: a struct literal starts with its type path
(`Point { x = 1 }`), a record with `.{`, and a capture list with `[`. Conditions are parenthesized, so a block after a
condition is never mistaken for part of it.

### 2. Bodies take an expression

```
Body → Block | StatementExpression

WhileStatement    → "while" "(" Expression ")" Body
ForStatement      → "for" "(" ForInit Expression? ";" StatementExpression? ")" Body
ForInStatement    → "for" "(" ( "let" "var"? | "var" )? IDENTIFIER "in" Expression ")" Body
LoopExpression    → "loop" Body
IfExpression      → "if" "(" Expression ")" Body ( "else" ( IfExpression | Body ) )?
ClosureExpression → CaptureList? "copy"? "once"? "var"? "|" Params? "|" ( "->" Type Block | Body )
MatchArm          → Pattern ( "if" Expression )? "=>" Body          // unchanged
```

```metel
while (n > 0) n -= 1;
for (x in xs) total += x;
let next := loop if (ready()) break take() else wait();
xs.map(|x| x * 2)
let tick := [&var count] || count += 1;
let x := if (c) { let t := f(); t + 1 } else 0;      // mixed branches
```

**What a body is.** A `StatementExpression`, as a match arm already accepts, so an assignment or a call is a body. A
braced body is one such expression, a block. A braceless body means exactly the block `{ e }`.

**Where a braceless body ends.** It is a full expression and extends as far to the right as possible, as in Rust,
Haskell and F#. It stops at `,`, `)`, `]`, `}`, `;`, or `else` for an `if` branch. So `f(|x| x + 1, y)` passes two
arguments, and `lines.map(|s| s |> trim() |> parse())` has the whole pipeline as its body. In statement position a
braceless loop or `if` body ends at its `;`.

**Closures.** A closure without a return annotation takes a body. With one, it keeps the block:
`|x| -> i64 { x * 2 }`, since a type followed directly by an expression would be ambiguous (`&`, `(` and `<` begin
both). Capture lists and the `copy`, `once` and `var` prefixes are unchanged.

**`if`.** RFC-0022 rules 1 to 4 hold as instances of this rule. **Rule 5 is removed** (decided 2026-12-24): the two
branches may differ, braced and braceless, since each is just an expression. Rule 4, the dangling-`else` rule, stays:
a braceless branch of an `if` that has an `else` cannot itself be an `if` without braces around it.

**Composition.** A closure is a primary expression, so it can be an operand of `>->`, and a braceless body takes the
rest of the chain: `parse >-> |x| x * 2 >-> show` reads `parse >-> (|x| (x * 2 >-> show))`. Since `*` binds tighter
than `>->`, the body composes a number, which is a type error. The diagnostic suggests parentheses:

```
error: `x * 2` is an i64, not a function, so it cannot be composed
  help: parenthesize the closure: `parse >-> (|x| x * 2) >-> show`
```

Making a closure body stop before `>->` would need a body level below composition, which sits above comparison
(`composition.legality-2`), and would cut off `|x| x > 0`. RFC-0205's hole sections, `(_ * 2)`, are delimited by their
own parentheses and are the point-free form for composition; that RFC is separate.

### 3. Expression bodies for `fun`

```
FunBody → Block | ":=" BracelessExpression ";" | ";"
```

The body form of every function declaration: free functions, methods in `extend` blocks, aspect methods' default
bodies, and local functions.

```metel
fun double(x: i64) -> i64 := x * 2;
fun valid(s: &String) -> bool := s |> trim() |> is_nonempty();
fun sign(x: i64) -> i64 := if (x < 0) -1 else 1;
fun origin() -> Point := Point { x = 0, y = 0 };          // a literal's braces are allowed
fun pair(a: i64) -> (i64, i64) := (a, a);
fun area(r: &Rect) -> f64 effects .{} := r.w * r.h;
fun pick<T>(a: T, b: T, first: bool) -> T where T: Copy := if (first) a else b;
fun bump(c: &var Counter) := c.n += 1;
extend Rect { fun width(&self) -> f64 := self.w; }
```

**`BracelessExpression`** (decided 2026-12-24) is a `StatementExpression` with no braced body at its top level. A
braced body is:

- a block expression, `{ … }`;
- a `match`;
- an `if`, `else`, loop or closure whose body is a block.

"Top level" excludes what is nested inside parentheses, brackets, call or method arguments, and the fields of a
literal. So literals (`Point { x = 0 }`, `.{ a = 1 }`, `[1, 2]`), tuples, and a closure block passed as an argument,
`xs.fold(0, |a, b| { a + b })`, are allowed. A body that has a braced body at its top level is written as a block body:

```
error: a body with a block is written as a block, not after `:=`
  help: `fun kind(x: i64) -> Kind { match (x) { 0 => Kind::Zero, _ => Kind::Other } }`
```

So each body has one spelling: braceless after `:=`, otherwise a block.

**Why `:=`.** "Walrus binds" (`reports/syntax/colon-classifies-equals-labels-walrus-binds.md`): a declaration binds a
name to a body, as `let` binds one to a value, and `:=` is already the parameter-default token. `=` labels
(`Point { x = 1 }`, `Discard<Effects = E>`), confuses a `where R = .{ .. }` clause, and lexes as `>=` after a generic
result written without a space. `=>` would put a second arrow after `->`, which RFC-0240 removed from function types.

**The signature is still written** (RFC-0193). An omitted return type means `()`, also with an expression body:

```
error: the body has type i64, but the return type is omitted, which means ()
  help: write the return type: `fun double(x: i64) -> i64 := x * 2;`
```

**With pipelines.** A `:=` body is a whole expression ending at `;`. `|>` is the loosest operator, so
`fun handle(req: Request) -> Response := req |> parse() |> route() |> render();` needs no parentheses. A point-free
definition stays a value, `let handle := parse >-> route >-> render;`, since a `fun` writes its parameters.

---

## Compared with other languages

| | Block expressions | Braceless loop and branch bodies | Closure expression bodies | Function expression bodies |
|---|---|---|---|---|
| Rust | yes | no | yes; a block after a return annotation | no |
| Kotlin | no (`run { }`) | yes | always braced | `fun f() = e`, inferred result |
| Scala 3 | yes | yes | yes | `def f: Int = e` |
| C# | no | yes | `x => e` | `int F() => e;` |
| Swift | no | no | always braced | no |
| Metel, this RFC | yes | yes | yes; a block after a return annotation | `fun f() -> T := e;`, written result, braceless only |

---

## Alternatives considered

- **`=` or `=>` for `fun` bodies.** See section 3.
- **`:=` with any expression, including `:= { … }`, left to the formatter.** Rejected 2026-12-24: two spellings of a
  block body, and `:=` reads well only before a braceless expression.
- **No expression bodies for `fun`.** Rejected: short accessors and predicates are the common case.
- **Keeping RFC-0022 rule 5.** Rejected 2026-12-24: once a block is an expression, requiring both branches to share
  a style is a local exception.
- **A closure body that stops before `>->`.** Not viable; see section 2.

---

## Integration

Spec text, on integration:

- **`grammar.md` is generated from the parser** (`metel-frontend/src/bin/gen_grammar.rs`). Until the parser changes,
  the chapters' productions are normative, with a "Pending" note in its preamble through core's `grammar-doc.toml`,
  as for attributes and `@native`.
- **A new section, Block expressions,** in `expressions/control-flow/index.md` (or its own page): the production, the
  value, the scope.
- **`expressions/control-flow/if-else.md`:** `legality-5` is removed. `legality-1` to `-4` are restated for `Body`.
- **`expressions/control-flow/index.md` (While, Loop) and `for-loops.md`:** the bodies take `Body`.
- **`functions/closures/capture-semantics.md`, `closures.legality-2`:** a closure without `->` takes `Body`; one with
  `->` takes a block.
- **`functions/declarations.md`:** `FunBody` and the braceless rule, with the two diagnostics.
- **Examples:** none need rewriting, since every old form stays valid.

Implementation is a separate step, tracked in metel-core.

---

## Open questions

1. **Formatter canonical forms.** Should the formatter turn `{ e }` bodies of one expression into braceless ones, or
   leave the author's choice? This RFC requires neither.

---

## Decision

**Outcome:** *(pending)*
