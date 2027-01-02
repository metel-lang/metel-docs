---
id: rfc-0310
title: "The Composition Operator >=>"
date: '2026-12-28'
status: under-review
bucket: core
updated: '2026-12-28'
tracking: 'https://github.com/metel-lang/metel-core/issues/2601'
---

> **Status — draft (2026-12-28).** Requested by the language owner. Split the same day from RFC-0309, which first
> carried both this rename and the tuple spelling `.( )`, after a review round on the combined text; its composition
> findings are resolved here (the operator slot, the pipeline form, RFC-0306's closure rule, the cutover).

> **Status — under review (2026-12-28).** Moved to review by the language owner; the cutover remains provisional

## Summary

Function composition is written `>=>`: `trim >=> to_lower >=> collapse_spaces`. It replaces `>->` (RFC-0258) with the
same meaning, precedence and associativity. `>->` becomes an error with a diagnostic suggesting `>=>`.

## Motivation

`>->` reads in two parts, a `>` and an arrow `->`, and that arrow is the one that introduces a type. `>=>` reads as
one arrow, is a known spelling for composition (Haskell's `>=>`, the "fish", composes effectful functions, as
Metel's composition does), and leaves `->` to types *(language owner)*. It is free: RFC-0258 considered `>=>` for
fallible stages and dropped it in favour of `?` on a stage.

## 1. The operator

`f >=> g` is RFC-0258's `f >-> g` under a new token: one closure, `?` on a stage, left-associative, between the range
and additive levels.

- **RFC-0306's rule carries over.** Within an operand of `>=>` that is not delimited, a braceless closure body is an
  error: `id >=> |n: i64| choose(n) >=> trace` is rejected, and `id >=> (|n: i64| choose(n)) >=> trace` is the
  delimited form. Parentheses delimit, and so does a tuple's `.( .. )` once RFC-0309 lands.
- **In a pipeline**, a chain is bound first and then called: `let both := f >=> g; x |> both()`. A pipeline stage
  is a written call, not a parenthesized callee, so RFC-0258 section 4's `x |> (f >-> g)()` is not valid and is not
  carried over.

## 2. Matching the token

**`>=>` is matched in its operator slot, not by a global longest match.** The grammar is scannerless, so the
composition operator is recognised only where an operator may follow an operand. A type closes its own `>` first:

```metel
type Id<T> := T;
fun main() {
    match (true) { _ if true: Id<boolean>=> {}, _ => {} }   // a guard ending in a type, then the arm's =>
}
```

keeps parsing, and `x: Id<i64>==1` stays a type followed by `==`. Where an operand is followed by `>=>`, it
composes: `f>=>g` and `f >=> g`. `a>=b` stays a comparison, and `a >= >b` and `x > => y` were never valid. These
are regression cases of the parser change.

```text
CompositionExpr  → TermExpression ( ">=>" TermExpression )*
```

The grammar documentation source, `grammar-doc.toml`, changes with the Pest rule, and `grammar.md` is regenerated.

## 3. What changes

There are no releases before B1 (language owner, 2026-12-27), so no migration tool is offered to users.

- **The rewrite.** `>->` appears in about 36 `.mtl` files of metel-core and 12 Markdown files of the docs. Every
  occurrence is the operator, so the rewrite is a token replacement, checked by parsing each changed file and running
  its fixture; occurrences inside string literals and comments are reviewed by hand.
- **Diagnostics.** The messages that name `>->` change, including the composition marker and the hard-coded
  `undefined name` filter for it, and `rfc.py`'s name for the operator.
- **The spec.** `grammar.md` (regenerated), `lexical.md`'s operator table, `expressions/composition.md` and the
  examples that compose.
- **The cutover, in three steps** *(provisional, as RFC-0309's)*. Core CI checks core against its docs pin and docs
  CI checks the spec's examples against core's rolling `develop` binary, so a single paired change fails one side:
  (1) core accepts both `>->` and `>=>`; (2) the spec moves, its examples checked by that binary, and the pin is
  bumped; (3) core rewrites its programs and `>->` becomes the error. If RFC-0309 is accepted at the same time, the
  two cutovers may share their steps.
- **Other consumers.** The website's syntax highlighting (`metel-website`) and `metel-lsp` (RFC-0225) are told of
  the change, with section 2's guard case as a test.
- **RFCs.** RFC-0258, RFC-0271 and RFC-0306 gain a note pointing here; their examples keep `>->` as history.

## Prior art

| Language | Left-to-right composition |
|---|---|
| Haskell | `>>>`, and `>=>` for effectful (Kleisli) functions |
| F#, OCaml | `>>` |
| Elm | `>>` |
| Metel today | `>->` (RFC-0258) |

## Alternatives considered

1. **Keep `>->`.** No change.
2. **Another spelling from RFC-0258's table** (`-|>`, `|>>`, `then`). `>=>` was chosen by the language owner.

## Open questions

None.

---

## Decision

**Outcome:** *(pending)*
