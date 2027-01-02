---
id: rfc-0240
title: "Spelling of Written Function Types"
date: '2026-11-16'
status: implemented
updated: '2026-12-02'
tracking: 'https://github.com/metel-lang/metel-core/issues/2134'
coverage:
  "1": { spec: "spec.functions.first-class-functions.legality-1" }
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2272'
impl_status: implemented
---

> **Status — under review (2026-11-22).** Taken to review as part of the metel-core v0.17.0 plan (#2134)

> **Status — accepted (2026-12-02).** Accept the standalone colon-delimited function type syntax with ordinary type grouping. RFC-0232 owns the generic alias and callable semantics.

> **Status — integrated (2026-12-02).** Specified colon-delimited function types, including qualifier scope, grouping, and the distinction from declaration and closure return annotations.

> **Status — implemented (2026-12-02).** The compiler parses colon-delimited function types, diagnoses retired spellings, and passes spec-anchored fixtures for grouping, tuple parameters, and closure annotations.

> **Amended by RFC-0307 (2026-12-24).** The result of a written function type may be left out, and an omitted result
> is `()`: `fun(i64)` is `fun(i64): ()`. The colon spelling, the retired arrow diagnostic and grouping stand.

## Summary

Write a function type as `fun(P0, ..., Pn): R`. The colon introduces the
result type. This RFC owns the surface grammar and migration. RFC-0232
owns the callable semantics and the generic `Fun<Args, Ret>` alias.

## Motivation

The pipe type syntax shares delimiters with closure literals. It becomes
harder to scan when a declaration takes or returns another callable. Starting
with `fun` identifies the construct as a function type, and the colon
introduces its result without adding another arrow to a nested signature.

## Design

### 1. Written function types

A written function type starts with optional existing function type qualifiers,
then `fun`, a parenthesized list of zero or more parameter types, a colon,
and a required result type. The result slot accepts a full type, including
another function type. Existing type grouping and tuple rules apply.

| Case | Spelling |
|---|---|
| Zero arguments | `fun(): i64` |
| Unit result | `fun(i64): ()` |
| Two arguments | `fun(i64, String): boolean` |
| One tuple argument | `fun((i64, String)): boolean` |
| A mutable copyable callable | `copy var fun(i64): i64` |
| Returns a copyable callable | `fun(i64): copy fun(i64): i64` |
| Same result with grouping | `fun(i64): (copy fun(i64): i64)` |
| Returns a one-element tuple | `fun(i64): (copy fun(i64): i64,)` |

Grouping can also delimit the complete function type, for example
`&(fun(i64): i64)` is a reference to a callable. A prefix qualifier
applies to the callable whose `fun` it precedes.

Named function declarations and closure return annotations retain the arrow.
For example:

```metel
fun wrap(f: fun(i64): String) -> fun(i64): String {
    |n: i64| -> String { f(n) }
}
```

## Alternatives considered

- The existing pipe form `|T| -> U` shares its delimiters with closure literals.
- The earlier `fun(T) -> U` design follows the declaration spelling more
  closely. A declaration taking and returning callables places several
  arrows in one signature.
- [Go](https://go.dev/ref/spec#Function_types) and [Zig](https://ziglang.org/documentation/#Functions) put the result directly after the parameter list. A colon gives
  the reader an explicit boundary in nested signatures.
- The generic alias can express the same signature when the parameter row
  is already available. RFC-0232 owns that spelling and its availability.

## Integration

Replace the pipe form in type position and diagnose the old spelling with
the new one. Migrate std, fixtures, and spec examples with a syntax-aware
rewrite. The parser and fixtures should cover zero arguments, explicit unit,
tuple versus multiple arguments, grouped nested result types, prefix
qualifiers, and declarations and closures that still use their arrow.

## Decision

**Outcome:** Use `fun(T): U` in type position. This revises the arrow form
chosen on 2026-11-23. Keep qualifiers in prefix position. Preserve existing
grouping, tuple, declaration, and closure syntax.
