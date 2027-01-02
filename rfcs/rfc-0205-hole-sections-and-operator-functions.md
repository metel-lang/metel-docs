---
id: rfc-0205
title: "Hole Sections and Operator Functions"
date: '2026-11-01'
status: draft
updated: '2026-12-27'
tracking: 'https://github.com/metel-lang/metel-core/issues/2142'
bucket: addition
---

> **Status — under review (2026-11-22).** Taken to review as part of the metel-core v0.17.0 plan (#2142)

> **Status — draft (2026-12-04).** It waits. An RFC is under review only while it is being settled (PROCESS.md).

> **Amended (2026-12-27).** Shares one rule for `_` with RFC-0314 (placeholder arguments): a `_` belongs to the innermost
> call or section around it, and a whole argument of a call belongs to the call. Section 1's rules 1, 3 and 4 are reworded,
> rules 6 to 8 are new, and open question 3 is narrowed.

## Summary

Two small conveniences for writing short function values without a full closure:

1. **Hole sections:** `(_ * 10)`, `(10 - _)`, `(_ + _)`, `(_.len())` are shorthand for closures
   whose parameters are the `_` holes, in order.
2. **Operator functions:** std exposes each operator as an ordinary function (`ops::add`,
   `ops::mul`, `ops::lt`, ...), so an operator can be passed where a function is expected.

Both lower to ordinary closures and calls before type checking; no new type-system concept
is introduced. This RFC is independent of RFC-0204 (pipelines); the two read
well together but neither requires the other.

---

## Motivation

Short closures carry a lot of noise today:

```metel
let total := List::from([1, 2, 3, 4])
    .filter(|x: i64| -> boolean { x % 2 == 1 })
    .map(|x: i64| -> i64 { x * 10 })
    .fold(0i64, |a: i64, x: i64| -> i64 { a + x });
```

Haskell's operator sections remove this noise, but a literal port does not fit Metel's
grammar: `(- 1)` is ambiguous with unary minus, `(*x)` with dereference, and `(&x)` with
borrowing. A hole marker avoids all three.

---

## Design

### 1. Hole sections

```
section := '(' expr-containing-holes ')'
```

An expression in grouping parentheses that contains one or more holes becomes a closure with one parameter per
hole, left to right. A hole is a bare `_` in *expression position* that is not a whole argument of a call; that one is a
placeholder of the call (RFC-0314). The holes are the closure
parameters:

| Written | Means |
|---|---|
| `(_ * 10)` | `\|x\| x * 10` |
| `(10 - _)` | `\|x\| 10 - x` |
| `(_ + _)` | `\|a, b\| a + b` |
| `(_.len())` | `\|s\| s.len()` |
| `(_ % 2 == 1)` | `\|x\| x % 2 == 1` |

Rules:

1. The section extends to the **nearest enclosing grouping parentheses** only. The parentheses of an argument list do not
   delimit one: `f((_ + 1))` passes a section, and `f(_ + 1)` is an error.
2. Parameter and return types are **inferred from context**; a section never takes annotations.
   Where context does not fix them (`let f := (_ + 1);`), it is a type error that asks for an
   annotated closure.
3. **A section captures only `Copy` locals, by value.** A closure that uses a local that is not `Copy` needs a capture list
   (`spec.functions.closures.legality-6`), and a section has no place to write one. Using such a local in a section is
   `T0026`, and the diagnostic suggests a closure with a capture list. Module-level names are not captures and are unrestricted.
4. **Innermost wins.** A `_` belongs to the innermost call or section around it (RFC-0314 section 3). A section therefore
   does not reach into a call's arguments: in `(f(_) + 1)` the `_` is a placeholder of `f`, and adding 1 to a function is an
   error. The diagnostic suggests `f >-> (_ + 1)` or `|x| f(x) + 1`.
5. `_` as a *pattern* wildcard is unaffected; the two are told apart by position.
6. Parentheses around a call whose only `_` are placeholders just group: `(clamp(_, 0, 3))` is `clamp(_, 0, 3)`. `(_)` alone is an error.
7. A call whose receiver is a hole cannot also have a placeholder: `(_.insert(0, _))` is an error, and is written
   `|xs, v| xs.insert(0, v)`.
8. The body of a section runs at every call, as a closure's does: `(_ * rate())` calls `rate` each time. A placeholder call
   evaluates its written arguments once.

### 2. Operator functions

Rather than inventing `(+)` as a bare-operator syntax, std exposes operators as ordinary
functions through the operator aspects (RFC-0011): `ops::add`, `ops::mul`, `ops::lt`, and so
on. They are usable anywhere a function value is:

```metel
let total := xs.fold(0, ops::add);
let sorted := xs.sort_by(ops::lt);
```

For two-hole cases a section is equivalent: `(_ + _)` and `ops::add` mean the same thing for
`i64`. `ops::*` additionally works for user types that implement the operator aspects.

### 3. Example

With both features, the motivating chain becomes:

```metel
let total := List::from([1, 2, 3, 4])
    .filter((_ % 2 == 1))
    .map((_ * 10))
    .fold(0, ops::add);
```

---

## Interactions

- **RFC-0240 (function type spelling):** sections produce values of `fun(A): B`.
- **RFC-0134 / RFC-0153 / RFC-0157 (closure qualifiers, default capture):** govern the closure a section becomes; rule 3
  limits what it may capture.
- **RFC-0314 (placeholder arguments):** `clamp(_, 0, 3)` fixes the arguments of a call; a section abstracts over an
  operator expression or a receiver. They combine: `filter(_, (_ % 2 == 1))`.
- **RFC-0011 (operator overloading, under review):** `ops::*` are the operator aspects' methods, so
  section 2 depends on that RFC (or on a hardcoded set of primitive operators until it lands).
  Section 1 does not.
- **RFC-0197 (generic closures):** a section is monomorphic; generic use needs that RFC.
- **RFC-0204 (pipelines):** sections can be passed as arguments to `|>` stages. RFC-0258 owns the `>->` operator and RFC-0271 a `then` method.
- **RFC-0203 (comprehensions):** overlaps on `map`/`filter` for simple expressions.
- **RFC-0201 (pattern synonyms):** `_` already appears as a wildcard in patterns; position
  distinguishes the two uses.

---

## Alternatives considered

1. **Haskell-style operator sections `(+ 1)`.** Rejected: ambiguity with unary operators,
   dereference and borrowing.
2. **Scala/Kotlin implicit `it` or numbered parameters (`$0`).** Less flexible (no multiple
   holes in order), and no syntactic marker at the closure boundary.
3. **Bare operators as values, `(+)`.** Possible alongside `ops::add`; rejected here to keep one
   mechanism.
4. **Do nothing**, leaving closures fully annotated. Valid; this RFC is ergonomics only.

---

## Open Questions

1. Should sections infer the parameter type from a *single* method call (`(_.len())`) when the
   context is ambiguous? That needs bidirectional inference not present in the two-pass checker.
2. Do hole sections need a hole-count limit (for example three) for readability?
3. Is it a problem that `f(_ + 1)` is an error while `f((_ + 1))` is a section? Rule 4 would allow a larger argument to
   delimit its own section, as Scala does, so this can be relaxed later. The cost is that `f(_)`, a function made from `f`,
   and `f(_ + 1)`, a call of `f`, would look alike.
4. Should `ops::*` be a module or a set of associated functions on the operator aspects?
5. Does a section's inferred closure count as `Copy`/`Clone` under RFC-0162's outcome when it
   captures nothing?
6. A hole inside inner grouping parentheses belongs to those, so `((_ + 1) * 2)` multiplies a function by 2 and is an error.
   Should the outermost grouping parentheses of an expression delimit the section instead?

---

## Decision

**Outcome:** *(pending)*
