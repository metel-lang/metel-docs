---
id: rfc-0309
title: "Tuple Spelling .( )"
date: '2026-12-28'
status: under-review
bucket: core
updated: '2026-12-28'
tracking: 'https://github.com/metel-lang/metel-core/issues/2600'
---

> **Status — draft (2026-12-28).** A surface change requested by the language owner, with the open choices decided
> the same day: the empty tuple is `.()` only; the spelling covers values, types and patterns; a tuple scrutinee is
> written `match .(a, b) { .. }`; and the change lands as this RFC, then the parser, the repository's programs and the
> spec in one step.

> **Revised after the review round (2026-12-28; 4 high, 4 medium, 3 low).** An explicit `-> .()` stays valid (section 1); grouping patterns stay
> (section 1); the empty record pattern `.{}` is made valid; the rewrite works on concrete spans with a queue for what
> a parse cannot reach, and the cutover runs in three steps so that each CI checks a matching pair (section 4).
> Three choices are provisional, for the language owner: the three-step cutover, printing values in the new
> spelling, and accepting `.{}` as a pattern.

> **Split (2026-12-28, language owner).** This RFC first also renamed the composition operator `>->` to `>=>`; that
> part, with its review findings (the operator slot, the pipeline form, RFC-0306's closure rule), is now RFC-0310.

> **Status — under review (2026-12-28).** Moved to review by the language owner after one review round; three provisional choices remain

## Summary

A tuple is written with a leading dot, as a record is: `.(1, "a")` is a value, `.(i64, String)` a type, and
`let .(x, y) := p;` a pattern. The empty tuple is `.()`, and a one-element tuple is `.(a)`, with no trailing comma.
Parentheses without a dot only group: `(a)` is `a`, and `()` alone is an error.

Nothing else changes: tuple field access stays `.0`, a tuple is still the row with numeric labels (RFC-0151), and
`.()` is the same type and value as `.{}` (RFC-0231).

## Motivation

**Parentheses do five jobs today.** `( )` groups an expression, builds a tuple, spells the unit `()`, wraps a call's
arguments and wraps a `match` scrutinee. Tuples need the trailing-comma rule `(a,)` to tell a one-element tuple from
grouping (RFC-0151), a rule Python and Rust share and that readers stumble on. With a prefix, `(a)` is grouping and
`.(a)` a tuple, by their first token.

**Tuples join their family.** A tuple is a row with the labels `.0`, `.1`, .. (RFC-0151), and a record is a row
written `.{ .. }` in values, types and patterns. `.( .. )` writes the positional row the way `.{ .. }` writes the
labelled one, so the dot marks a row in both, and the empty tuple `.()` sits beside the empty record `.{}`, which
RFC-0231 already made the same type.

## 1. Tuples

| | Today | With this RFC |
|---|---|---|
| Value | `(1, "a")` | `.(1, "a")` |
| One element | `(a,)` | `.(a)` |
| Empty | `()` | `.()` |
| Type | `(i64, String)`, `()` | `.(i64, String)`, `.()` |
| Pattern | `let (x, y) := p;`, `(x, _) => ..` | `let .(x, y) := p;`, `.(x, _) => ..` |
| Scrutinee | `match (a, b) { .. }`, `match () { .. }` | `match .(a, b) { .. }`, `match .() { .. }` |
| Grouping | `(a)`, `(T)` | unchanged |
| Field access | `p.0` | unchanged |

- **Values, types and patterns** take the same spelling, as records do. A trailing comma is allowed and changes
  nothing: `.(a,)` is `.(a)`.
- **The empty tuple is `.()` only.** `()` alone is an error with a diagnostic suggesting `.()`; `.{}` remains the same
  type and value (RFC-0231), as today. `Result<.(), E>` and `Ok(value = .())` are the new spellings of the common
  cases.
- **An explicit unit result stays valid.** A function that returns nothing may omit its result (RFC-0193) or write
  it, `fun unit() -> .() { .() }`, as RFC-0231 section 1 admits `-> ()` today; a closure may write `|| -> .() {}`;
  and a callable type writes its result `fun(): .()`, which RFC-0307 lets it omit. The rewrite keeps each written
  result written and each omitted one omitted. The retired function-type spelling `fun() -> ()` (RFC-0240) keeps its
  diagnostic, now suggesting `fun(): .()`. `types/primitives.md`'s sentence that the unit is written only as a type
  argument is corrected.
- **Grouping patterns stay.** `(x)` in a pattern groups, as today: `match (7) { (x) => x }` binds the scalar, and
  `let .((x), .(y)) := p;` destructures a pair whose second element is a one-element tuple. Patterns appear where they
  do today, `let` and `var` and `match` arms; `for` and closure parameters still take names.
- **The empty record pattern.** `.{}` is the same type as `.()`, and the spec already lets record and tuple patterns
  match either; the parser's record pattern needs a field or a rest today. Both `.()` and `.{}` become valid patterns
  *(provisional)*, so `match .() { .{} => {} }` and `let .() := .();` work; `extend .(): A` and `extend .{}: A` are
  one implementation, and a second is the overlap error. A branded empty projection `Name.{}` stays a type of its
  own. `match .() {}` parses but is not exhaustive, since the unit has a value.
- **Calls are unchanged.** `f()` and `f(a, b)` are argument lists, not tuples, and a call with one tuple argument is
  `f(.(a, b))`. Callable types follow: `fun(.(i64, String)): .()` takes one tuple argument and `fun(i64, String): .()`
  two. A callable aspect's argument row keeps its row spelling, `Call<Args, .()>` with `args: .{ Args }`, and a
  variadic row (RFC-0247) keeps `<.._Args>` and `..rest: .{ _Args }`, so `log("info", .(x, y))` passes one tuple.
- **A `match` scrutinee** is a parenthesized expression, `match (x) { .. }`, or a tuple literal standing alone,
  `match .(a, b) { .. }` and `match .() { .. }`, which replace the two forms the scrutinee rule names today.
  `match (.(a, b))` is also valid, as any parenthesized expression is.
- **Where `.(` may stand.** `.(` begins a tuple only where a primary expression, a type or a pattern begins: postfix
  `.` takes a field name, an index or `@name`, so `f().(1)` is an error, while `.(1).0` is the field `0` of a tuple.
  `.(` is two tokens and may be written `. (`, as `.{` may. A statement may begin with a tuple: `if (true) {} .();` is
  two statements, under RFC-0306's statement rule. A float needs digits on both sides of its dot, so `1.(` is not a
  float. In types, `Box<.(i64)>.{ .value }` is the projection of `Box`, and `.(i64).{ .0 }` is an error, since a
  projection needs a named base.

## 2. Grammar

```text
TupleExpr        → ".(" ( Expression ( "," Expression )* ","? )? ")"
TupleType        → ".(" ( Type ( "," Type )* ","? )? ")"
TuplePattern     → ".(" ( Pattern ( "," Pattern )* ","? )? ")"
GroupedPattern   → "(" Pattern ")"
RecordPattern    → ".{" RecordFieldPatternList? "}"        // `.{}` becomes valid
GroupedExpr      → "(" Expression ")"
MatchScrutinee   → "(" Expression ")" | TupleExpr
```

`TupleOrParen`, `OneElementTupleComma` and the unit forms `"()"` of expressions, types and patterns are removed;
`GroupedType` and the grouping alternative of today's tuple pattern stay, as `GroupedPattern`. The grammar documentation source, `grammar-doc.toml`,
changes with the Pest rules, and `grammar.md` is regenerated from them.

## 3. What changes

There are no releases before B1 (language owner, 2026-12-27), so no migration tool is offered to users. The
repository's own programs are rewritten by a tool of the repository.

**The rewrite.** A successful parse of a file is not enough to drive it:

- **Concrete spans in the old grammar.** The tool walks the old grammar's parse tree and edits by byte span: a tuple
  expression, type or pattern gains its dot, a one-element tuple loses its comma, `()` as a unit becomes `.()`, a
  grouping keeps its parentheses. It never works from the lowered tree, which erases
  distinctions such as `()` against `.{}`.
- **Interpolations.** Code inside `${ .. }` is reparsed by the parser from the unescaped text; the tool does the same
  and maps each edit back to the original bytes, escapes included. A string's own text is never edited:
  in `assert("${()}" == "()");` the tool rewrites the interpolated `()` and leaves the expected `"()"`, which the
  rendering rule below changes to `".()"` through the reviewed queue.
- **What a parse cannot reach** goes to a reviewed queue, not to text search: fixtures that are meant to fail to
  parse, fixtures whose error comes after the first syntax error, Metel written in Rust strings and tests, doc fences
  in the spec, and fixture sidecars that assert message text, lines or columns.
- **Validation.** After the rewrite every fixture still passes, or fails with the same code and an updated position,
  and the tool reports each file it did not change.

**Rendering and diagnostics.** A tuple and the unit print in the new spelling *(provisional)*: `println(.{})` prints
`.()`, and a one-element tuple prints `.(5)`, so output and source agree and a fix-it can quote a value. RFC-0151
sections 5 and 5a and `types/tuples.md` change with it, and so do the fixtures that assert the old output. The
diagnostics that print tuple types or the unit change, including the interpolation path's `P0001`, and so does
`reference/error-codes.md`.

**The standard library** and its documentation change together: `stdlib/core.mtl`, `stdlib/fs.mtl` and the
`runtime.md` signatures they must match (`check_stdlib_docs`).

**The cutover, in three steps** *(provisional)*. Core CI checks core against its docs pin, and docs CI checks the
spec's examples against core's rolling `develop` binary, so a single paired change fails one side whichever merges
first. So:

1. **Core accepts both spellings.** The parser takes the old and the new, with no warning. Core's fixtures still use
   the old spelling, so core CI passes against the current pin. This is a state of the repository, not a release.
2. **The spec moves.** The docs PR rewrites the spec, its examples and RFC-0309's integration. Its examples check
   against the rolling binary from step 1, which accepts the new spelling. A pin bump then gives core the new spec.
3. **Core drops the old spelling.** The rewrite tool runs over core's programs, the old forms become the errors of
   section 1, and core CI checks the result against the pin from step 2. A final check confirms that the
   pinned spec's examples pass on the new binary. If RFC-0310 is accepted at the same time, the two cutovers may
   share their steps.

**Other consumers.** The website's syntax highlighting (`metel-website`) and `metel-lsp` (RFC-0225) are told of the
change, with the leading dot and its boundaries (section 1) as test cases; neither is in this repository.

**RFCs.** RFC-0151, RFC-0156, RFC-0231, RFC-0232, RFC-0247 and RFC-0306 gain a note pointing here; their
examples keep the old spelling as history.

## Prior art

| Language | Tuple | Empty | One element |
|---|---|---|---|
| Rust, Python | `(a, b)` | `()` | `(a,)` |
| Swift, Haskell | `(a, b)` | `()` | none |
| F#, OCaml | `a, b` | `()` | none |
| Erlang | `{a, b}` | `{}` | `{a}` |
| Zig | anonymous struct `.{ a, b }` | `.{}` | `.{a}` |

Zig's leading dot for anonymous literals is the closest precedent for `.( )`; Erlang shows a one-element tuple needs
no comma once tuples have their own brackets.

## Alternatives considered

1. **Keep `( , )`.** No change; keeps the trailing-comma rule and parentheses' five jobs.
2. **Keep `()` as the unit beside `.( )` tuples.** Familiar and short, but the empty tuple would have its own spelling
   beside every other tuple. Not taken (language owner).
3. **Tuples as anonymous records, `.{ a, b }`.** One bracket for both rows; but `.{ x }` is already a record with the
   field `x` (field shorthand), so a positional row needs a bracket of its own.

## Open questions

None.

---

## Decision

**Outcome:** *(pending)*
