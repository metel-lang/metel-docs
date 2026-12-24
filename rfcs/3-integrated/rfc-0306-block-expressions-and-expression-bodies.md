---
id: rfc-0306
title: "Block Expressions and Expression Bodies"
date: '2026-12-24'
coverage:
  "1": { spec: "spec.expressions.control-flow.blocks.legality-1" }
  "2": { spec: "spec.expressions.control-flow.bodies.legality-1" }
  "3": { spec: "spec.functions.named-function-declarations.legality-3" }
  "4": { spec: "spec.expressions.control-flow.if-else.legality-4" }
status: integrated
bucket: core
updated: '2026-12-24'
tracking: 'https://github.com/metel-lang/metel-core/issues/2585'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2586'
impl_status: not-started
---

> **Draft (2026-12-24, language owner).** The design choices below were made by the language owner in discussion on
> 2026-12-24: mixed `if` branches allowed, a closure with a return annotation keeps its block, `fun` takes a braceless
> body after `:=` as a grammar rule, and literals and tuples count as braceless.

> **Status — under review (2026-12-24).** Design choices made by the language owner, 2026-12-24; three adversarial review rounds applied

> **Status — accepted (2026-12-24).** Accepted by the language owner, 2026-12-24

> **Status — integrated (2026-12-24).** Spec text landed in the control-flow, assignment, composition, closure and declaration chapters; the parser work is metel-core#2586

## Summary

1. **A block is an expression.** `let x := { let y := f(); y + 1 };` is valid, and a bare block is a statement.
2. **Every body takes an expression.** `while`, `for`, `for … in`, `loop`, closures without a return annotation, and
   both branches of `if`/`else` accept a single expression or statement-shaped expression in place of a block, with
   a block being one such expression.
3. **A `fun` takes a braceless body after `:=`.** `fun double(x: i64) -> i64 := x * 2;`. A body with a block, a
   `match` or a braced branch is written as a block body, so each body has one spelling.

This amends RFC-0022 (its rule 5 is removed, and its other rules are read as instances of the general rule) and
RFC-0154 (closure bodies are no longer block-only). Two programs accepted today become errors (section 4,
Migration). Otherwise it changes no semantics: every new form means what the braced form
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
BlockItem         → … | BlockLikeStatement
BlockLikeStatement → ( Block | IfExpression | MatchExpression | LoopExpression ) ( ";" | EndsInBrace !"}" )
                     // replaces BlockExprStmt; EndsInBrace: the statement's last token is `}`
```

A block's value is its tail expression, or `()` without one. Its bindings end at its closing brace, with the drop order
of any block (`spec.ownership.drop-order`), so `let r := { let n := 1; &n }; use_ref(r);` is rejected by the existing
live-loan rules. Nothing else changes: a block that is the body of an `if` or a loop today is the same block.

A `{` that begins an expression is free in Metel's grammar: a struct literal starts with its type path
(`Point { x = 1 }`), a record with `.{`, and a capture list with `[`. Conditions are parenthesized, so a block after a
condition is never mistaken for part of it, and `if (c) Point { x }` is a struct literal as before. `return { x }`
and `break { x }` take the block as their operand.

**A block-like expression at the start of a statement ends that statement** (adversarial review, 2026-12-24; Rust's
rule). A block, `if`, `match` or `loop` that begins a statement is the whole statement, unless it is the last item
before the enclosing `}` with no `;`, where it is the block's tail. **Its `;` follows one token rule** (confirming
review, 2026-12-24): a statement may leave out its `;` only when its last token is `}`. That is so for a block, for
every `match`, whatever its arms, and for an `if` or loop whose last body is braced. A written `;` always ends the
statement, even right before `}`:

```metel
fun answer() -> i64 { { 42 } }          // 42: the inner block is the tail
fun run() { { f }(); }                  // the block `{ f }`, then the statement `();` — f is not called
fun run() { ({ f })(); }                // grouped: f is called
let n := { 1 } + 2;                     // not at the start of a statement: one expression
match (x) { _ => () } println("next"); // a match ends at its own `}`
if (c) n -= 1; next();                  // a braceless last body: the `;` is required
if (c) () println("next");              // error: the statement does not end in `}`, so it needs `;`
```

The same holds for the existing `if`, `match` and `loop` statements, which `BlockExprStmt` already parses this way. A
block-like statement is followed by a new statement. Where that cannot begin one, as with `.len()`, `+ 1`, `as T` or
`: T`, the error names the grouping fix:

```
error: a block at the start of a statement ends it
  help: group it to continue the expression: `({ 1 }) : i64`
```

### 2. Bodies take an expression

```
Body          → Block | StatementExpression
StatementBody → Block | StatementExpression ";"      // a braceless loop body takes its own `;`

WhileStatement    → "while" "(" Expression ")" StatementBody
ForStatement      → "for" "(" ForInit Expression? ";" StatementExpression? ")" StatementBody
ForInStatement    → "for" "(" ( "let" "var"? | "var" )? IDENTIFIER "in" Expression ")" StatementBody
LoopExpression    → "loop" Body
IfExpression      → "if" "(" Expression ")" Body ( "else" ( IfExpression | Body ) )?
ClosureExpression → CaptureList? "copy"? "once"? "var"? "|" Params? "|" ( "->" Type Block | Body )
MatchArm          → Pattern ( "if" Expression )? "=>" Body          // unchanged
```

```metel
while (n > 0) n -= 1;
for (; c; step()) tick();                   // the header's `;` belong to the header
for (x in xs) total += x;
let v := loop break 42;                     // `loop` is an expression: the `;` is the binding's
let next := loop if (ready()) break take() else wait();
xs.map(|x| x * 2)
let tick := [&var count] || count += 1;
let x := if (c) { let t := f(); t + 1 } else 0;      // mixed branches
```

**A statement loop's braceless body takes its `;`** (adversarial review, 2026-12-24): `StatementBody` consumes it, so
`while (c) tick() next();` is an error, as two statements need a terminator between them. The `;` inside a `for`
header belong to the header. An `if` in statement position follows section 1's token rule, so `if (c) n -= 1;` is one
statement and `if (c) a() b();` is an error; a `match` ends at its own `}`.

**What a body is, and how it lowers.** A `StatementExpression`, as a match arm already accepts, so an assignment or a
call is a body. A braced body is one such expression, a block. A braceless body lowers to a block:

- a value expression `e` to `{ e }`, with `e` as the tail;
- an assignment, plain or compound, to `{ a = 1; }`, a block with one statement and no tail, whose value is `()`.

So `let u := if (c) a = 1 else ();` has type `()`. This amends `assignment.legality-3`, which lists where an assignment
appears: the bodies of section 2 and section 3 join match arms. An assignment is still not an operand, an argument, a
condition or an initializer, so `f(a = 1)` is a keyword argument and `if (a = 1)` is a syntax error.

**A body that begins with `{` is that block** (adversarial review, 2026-12-24), as in section 1. So `_ => { f }(),` is an
error at `(`, and `if (c) { f }() else g()` an error at `(`. A block-headed expression used as a body is grouped:
`_ => ({ f }()),`, `_ => ({ 1 } : i64),`.

**Where a braceless body ends.** Otherwise it is a full expression and extends as far to the right as possible, as in
Rust, Haskell and F#. It stops at `,`, `)`, `]`, `}`, `;`, or `else` for an `if` branch. So `f(|x| x + 1, y)` passes two
arguments, a closure in a match arm, a field or an argument ends at its comma, and `lines.map(|s| s |> trim() |> parse())`
has the whole pipeline as its body.

**Closures.** A closure without a return annotation takes a body. With one, it keeps the block:
`|x| -> i64 { x * 2 }`, since a type followed directly by an expression would be ambiguous (`&`, `(` and `<` begin
both). Capture lists and the `copy`, `once` and `var` prefixes are unchanged. `|| .{}` is a closure returning an empty
record, and `|| count += 1` one that assigns; `a || b` is still a logical or, since a closure head begins an expression.

**`if`.** RFC-0022 rules 1 to 3 hold as instances of this rule. **Rule 5 is removed** (decided 2026-12-24): the two
branches may differ, braced and braceless, since each is just an expression.

**Delimited.** The rules below ask what lies **outside delimiters**. A token is inside delimiters when it is within
`( )`, `[ ]` (an array, an index or a capture list), `{ }` (a block, a `match`, a struct literal), `.{ }`, an argument
list, or a string interpolation `${ }`. Each rule is a check on tokens, so it has no structure to miss (confirming
review, 2026-12-24). The delimiters are those of the parse, not raw characters (third review, 2026-12-24): the parser
first recognizes a closure's parameter list `|…|` and type arguments `::<…>` and `<…>` in a type, and those spans are
delimited; a `<` or `>` elsewhere is a comparison and delimits nothing. So in
`match () { _ => || |x: i64, y: i64| first::<i64, bool>(x, true), }` only the last comma ends the arm.

**Dangling `else`: RFC-0022 rule 4, as a token rule** (third review, 2026-12-24). RFC-0022 rule 4 says a braceless
outer branch cannot contain an inner `if`-`else`. As a token rule: **a braceless `then` branch may not contain an `if`
that has an `else`, outside delimiters**, whether or not the outer `if` has an `else` of its own. It is checked on the
`then` branch's tokens, so how the `else` would attach plays no part:

```metel
if (a) if (b) f() else g();                        // error, as RFC-0022 rule 4 says
if (a) n = if (b) () else println("else");         // error: an if-else in the assignment's right-hand side
if (a) return if (b) 1 else 2;                     // error: an if-else in `return`'s operand
let u := if (a) loop if (b) break else tick();     // error: an if-else in the loop body
if (a) consume >-> |x| if (b) f(x) else g(x);      // error: an if-else in the closure body
if (a) if (b) f();                                 // allowed: no else, so nothing to attach
if (a) { if (b) f() else g() } else h();           // braced: allowed
if (a) n = (if (b) 1 else 2) else m();             // parenthesized: allowed
if (a) x else if (b) y else z                      // an else-if chain is on the else side: allowed
if (a) x else n = if (b) 1 else 2;                 // an if-else in an else branch: allowed
```

The rule is conservative, as RFC-0022's is: it rejects some unambiguous forms, and braces or parentheses fix each. In
exchange, no reader or parser has to decide which `if` an `else` belongs to.

**Composition.** A closure is a primary expression, so it can be an operand of `>->`, and a braceless body would take
the rest of the chain. That is not always a type error: with `choose(n: i64) -> fun(i64): i64` and a printing
`trace<T>(x: T) -> T`,

```metel
let f := id >-> |n: i64| choose(n) >-> trace;     // the body is choose(n) >-> trace: it type-checks
let g := id >-> (|n: i64| choose(n)) >-> trace;   // trace runs on the callable choose returns
```

both type-check, and `f(0)` and `g(0)` print at different times. So it is an error (adversarial review, 2026-12-24;
a token rule since the confirming review): **within an operand of `>->` that is not delimited, a braceless closure's
body may not contain a `>->` outside delimiters**, at any depth, through `if` branches and nested closures alike. So
`id >-> |n: i64| if (c) choose(n) else choose(n) >-> trace` is an error, and so is a closure in a conditional stage,
`id >-> if (c) choose else |n: i64| choose(n) >-> trace` (third review, 2026-12-24). The left operand and `|>` need
nothing more: a leading `|n: i64| choose(n) >-> trace` is one closure, grouped to be an operand, and a pipeline stage is
a written call. Either the closure or its body is grouped:

```
error: this closure's body takes the rest of the composition chain
  help: parenthesize the closure: `id >-> (|n: i64| choose(n)) >-> trace`
  help: or its body, if the chain belongs inside: `id >-> |n: i64| (choose(n) >-> trace)`
```

A `?` keeps RFC-0258's reading (`composition.legality-4`): in `id >-> (|n: i64| maybe(n))? >-> finish` it marks a
stage, and in `id >-> |n: i64| maybe(n)?` it is inside the closure's body, which then may not continue the chain.

A closure body stopping before `>->` instead would need a body level below composition, which sits above comparison
(`composition.legality-2`), and would cut off `|x| x > 0`. RFC-0205's hole sections, `(_ * 2)`, are delimited by their
own parentheses and are the point-free form for composition; that RFC is separate.

**Pipelines.** A stage is a written call (`pipelines.legality-1`), so `x |> |y| f(y)` is not a stage, while
`x |> map(|y| f(y))` is, with the closure as an argument.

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
extend Point { fun origin() -> Point := Point { x = 0, y = 0 }; }   // a literal's braces are allowed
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

**Top level, precisely** (a token rule since the confirming review, 2026-12-24). A braced body counts when it is not
inside one of these, which the check never looks into:

- parentheses, including a tuple and a grouped expression;
- brackets: an array literal, an index, a capture list such as `[x = { 1 }]`;
- the argument list of a call or method call;
- the entries of a struct or record literal, fields and spreads (`.{ ..base }`) alike;
- a string interpolation `${ … }`.

Everything else is checked, at any depth: operands of every operator, unary and range included, casts, `?`, postfix
receivers, `return` and `break` operands, `if` branches and loop and closure bodies. A `match` is a braced body at its
own node. A block is tested at its opening `{` and a `match` at its keyword, before their own braces are entered, so
`:= { 2 };` is an error and `:= ({ 2 });` is allowed. The check reads `FunBody` only: a parameter default is part of the
signature, and `fun run(cb: fun(): i64 := || { 1 }) -> i64 := cb();` is allowed.

```metel
fun f() -> i64 := 1 + { 2 };                       // error: a block is an operand at the top level
fun f() -> i64 := loop break { 2 };                // error: through `break`'s operand
fun f() -> i64 := ({ 2 });                         // allowed: grouped; the formatter keeps these parentheses
fun f() -> String := "${ { 2 } }";                 // allowed: inside an interpolation
fun make() -> fun(): i64 := [x = { 1 }] || x;     // allowed: inside a capture list
fun f() -> .{ .a: i64 } := .{ .a = { 0 } };        // allowed: inside a literal's entry
fun total(xs: &List<i64>) -> i64 := xs.fold(0, |a, b| { a + b });   // allowed: inside an argument list
fun make() -> fun(i64): i64 := |x| { x + 1 };      // error: a closure whose body is a block
```

Constructs from other drafts that carry braces (`unsafe { … }` in RFC-0026, `comptime if` in RFC-0132, `with` in
RFC-0113, handlers in RFC-0140) are braced bodies when they integrate, unless their RFC says otherwise. A body that has
a braced body at its top level is written as a block body:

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
definition stays a local value, since a `fun` writes its parameters and a module-level `let` may not build a closure
(`declarations.variables.constants`):

```metel
fun serve(reqs: List<Request>) {
    let handle := parse >-> route >-> render;
    for (r in reqs) send(handle(r));
}
```

**Everything else about the declaration holds.** A `:=` body changes only how the body is written:

- a local function keeps its rules: it is hoisted and captures nothing (`functions.local-functions`,
  `closures.legality-37`), so inside a function that declares `n`, `fun bump() := n += 1;` is an error, as with a
  block body;
- an aspect method with a `:=` body has a default body, `aspect A { fun required(&self); fun shown(&self) := self.required(); }`,
  so the `AspectMethod` production takes `FunBody` too;
- a native function has no body: `@native fun host() := ();` is an error, as is a native function with a block
  (`functions.native-declarations.legality-1`).

**With effect rows** (depends on RFC-0245, which adds `effects` clauses; one rule with RFC-0307). **Where a declaration's
return type stops** (third review, 2026-12-24): in a declaration's return annotation, an ungrouped trailing row belongs
to the declaration, also when the return type is a function type whose own result is a function type:

```metel
fun make() -> fun() effects .{ .Log } := callback;              // the row is make's
fun make() -> fun(): fun() effects .{ .Log } := callback;       // still make's
fun make() -> (fun() effects .{ .Log }) := callback;            // grouped: the returned callable's
```

In every other type position a row belongs to the innermost `fun` (RFC-0307), with the result written or left out.
RFC-0245 sections 2 and 3 own the combined production, and both RFCs refer to it when they integrate.

---

### 4. Migration

Two programs accepted by the current parser become errors (third review, 2026-12-24):

- **A braceless `if` statement without `;`** before another statement. RFC-0022's 2026-08-19 correction records that
  the parser accepts `if (true) println("first")` followed on the next line by `println("second");`. Section 1's token
  rule requires the `;`, since the statement does not end in `}`.
- **An `if`-`else` in an operand of a braceless branch,** such as `if (a) return if (b) 1 else 2;`. The current parser
  checks only an `if` directly in the branch; the token rule of section 2 checks every `if`-`else` outside delimiters.

Both are fixed by adding `;` or braces, which a fix-it suggests.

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
- **The statement rule of section 1:** `BlockLikeStatement` replaces `BlockExprStmt`, with the grouping diagnostic.
- **`expressions/control-flow/if-else.md`:** `legality-5` is removed; `legality-4` becomes the generalized dangling-`else`
  rule; `legality-1` to `-3` are restated for `Body`.
- **`expressions/control-flow/index.md` (While, Loop) and `for-loops.md`:** loops take `StatementBody`, `loop` takes
  `Body`.
- **`expressions/assignment.md`, `legality-3`:** the new body positions, and the lowering of an assignment body.
- **`functions/closures/capture-semantics.md`:** `closures.legality-1`, `-2` and `-3` and the chapter introduction: a
  closure without `->` takes `Body`, one with `->` a block.
- **`expressions/composition.md`:** the rule for a braceless closure operand of `>->`.
- **`expressions/patterns`, pattern-matching `legality-1`:** a body that begins with `{` is that block.
- **The record chapters** (record labels `legality-4`), which describe a closure body as block-only.
- **`functions/declarations.md`:** `FunBody`, the braceless predicate, and the diagnostics; the `AspectMethod`
  production and default methods; `native-declarations.legality-1` for `:=`.
- **Fixtures:** the mixed-arm fixture that is rejected today becomes accepted; new rejections for the statement rule,
  dangling `else`, the `>->` operand rule, the braceless predicate, and the block-scope borrow above.
- **Examples and fixtures:** every old form stays valid except the two of section 4, whose fixtures are updated.

Implementation is a separate step, tracked in metel-core.

---

## Open questions

1. **Formatter canonical forms.** Should the formatter turn `{ e }` bodies of one expression into braceless ones, or
   leave the author's choice? This RFC requires neither.

---

## Decision

**Outcome:** *(pending)*
