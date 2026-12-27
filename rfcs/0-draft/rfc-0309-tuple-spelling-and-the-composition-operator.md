---
id: rfc-0309
title: "Tuple Spelling .( ) and the Composition Operator >=>"
date: '2026-12-28'
status: draft
bucket: core
---

> **Status — draft (2026-12-28).** Two surface changes requested by the language owner, with the open choices decided
> the same day: the empty tuple is `.()` only; the spelling covers values, types and patterns; a tuple scrutinee is
> written `match .(a, b) { .. }`; and the change lands as this RFC, then the parser, the repository's programs and the
> spec in one step.

## Summary

1. A tuple is written with a leading dot, as a record is: `.(1, "a")` is a value, `.(i64, String)` a type, and
   `let .(x, y) := p;` a pattern. The empty tuple is `.()`, and a one-element tuple is `.(a)`, with no trailing comma.
   Parentheses without a dot only group: `(a)` is `a`, and `()` alone is an error.
2. Function composition is written `>=>`: `trim >=> to_lower >=> collapse_spaces`. It replaces `>->` (RFC-0258) with
   the same meaning, precedence and associativity.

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

**`>=>` for composition** *(language owner)*. `>->` reads in two parts, a `>` and an arrow `->`, and the arrow is
the one that introduces a type. `>=>` reads as one arrow, is a known spelling for composition (Haskell's `>=>`, the
"fish", composes effectful functions, as Metel's composition does), and leaves `->` to types. It is free: RFC-0258
considered `>=>` for fallible stages and dropped it in favour of `?` on a stage.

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
  cases. A function that returns nothing still omits `->`.
- **Calls are unchanged.** `f()` and `f(a, b)` are argument lists, not tuples, and a call with one tuple argument is
  `f(.(a, b))`.
- **A `match` scrutinee** is a parenthesized expression, `match (x) { .. }`, or a tuple literal standing alone,
  `match .(a, b) { .. }` and `match .() { .. }`, which replace the two forms the scrutinee rule names today.
  `match (.(a, b))` is also valid, as any parenthesized expression is.
- **Lexing.** `.(` is a token sequence that only begins a tuple: it does not follow an expression anywhere today
  (field access is `.name` or `.0`, a comptime method `.@name(..)`), and in types `T.{ .. }` is a projection while
  `T.( .. )` is not a form.

## 2. Composition

`f >=> g` is RFC-0258's `f >-> g` under a new token: one closure, `?` on a stage, left-associative, between the range
and additive levels. `>=>` is one token by the longest match, so `a>=>b` composes; `>=` and `=>` are unaffected
where `>=>` does not occur, and `a >= >b` and `x > => y` were never valid. The only text that changes meaning is the
former `>->`, which becomes an error with a diagnostic suggesting `>=>`.

## 3. Grammar

```text
TupleExpr        → ".(" ( Expression ( "," Expression )* ","? )? ")"
TupleType        → ".(" ( Type ( "," Type )* ","? )? ")"
TuplePattern     → ".(" ( Pattern ( "," Pattern )* ","? )? ")"
GroupedExpr      → "(" Expression ")"
MatchScrutinee   → "(" Expression ")" | TupleExpr
CompositionExpr  → TermExpression ( ">=>" TermExpression )*
```

`TupleOrParen`, `OneElementTupleComma` and the unit forms `"()"` of expressions, types and patterns are removed.

## 4. What changes

There are no releases before B1 (language owner, 2026-12-27), so no migration tool is planned. The repository's own
programs change in one step with the parser:

- **metel-core:** `grammar.pest` and the parser, the diagnostics that print tuples, unit and `>->`, the standard
  library, every test fixture and example. The rewrite is done by a tool built on the parser, which knows a tuple
  from a call or a grouping, not by text search.
- **The spec:** `grammar.md` (regenerated), `lexical.md`'s operator table, `types/tuples.md`,
  `expressions/composition.md`, the pattern and `match` chapters, and every example that writes a tuple, the unit or
  `>->`. Doc examples are checked against the interpreter, so the spec change lands with the parser change and the
  docs pin bump.
- **RFCs.** RFC-0151, RFC-0231 and RFC-0258 gain a note pointing here; their examples keep the old spelling as
  history.

## Prior art

| Language | Tuple | Empty | One element | Composition |
|---|---|---|---|---|
| Rust, Python | `(a, b)` | `()` | `(a,)` | none |
| Swift | `(a, b)` | `()` | none | none |
| Haskell | `(a, b)` | `()` | none | `.`, `>>>`, and `>=>` for effectful functions |
| F#, OCaml | `a, b` | `()` | none | `>>` |
| Erlang | `{a, b}` | `{}` | `{a}` | none |
| Zig | anonymous struct `.{ a, b }` | `.{}` | `.{a}` | none |

Zig's leading dot for anonymous literals is the closest precedent for `.( )`; Erlang shows a one-element tuple needs
no comma once tuples have their own brackets.

## Alternatives considered

1. **Keep `( , )`.** No change; keeps the trailing-comma rule and parentheses' five jobs.
2. **Keep `()` as the unit beside `.( )` tuples.** Familiar and short, but the empty tuple would have its own spelling
   beside every other tuple. Not taken (language owner).
3. **Tuples as anonymous records, `.{ a, b }`.** One bracket for both rows; but `.{ x }` is already a record with the
   field `x` (field shorthand), so a positional row needs a bracket of its own.
4. **Keep `>->`**, or another spelling from RFC-0258's table. `>=>` was chosen by the language owner.

## Open questions

None.

---

## Decision

**Outcome:** *(pending)*
