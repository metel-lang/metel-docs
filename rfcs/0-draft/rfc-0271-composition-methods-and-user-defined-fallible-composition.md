---
id: rfc-0271
title: "Composition Methods and User-Defined Fallible Composition"
date: '2026-12-03'
status: draft
bucket: undecided
---

> **Status — draft (2026-12-03).** Split from RFC-0258 when it was narrowed to the `>->` operator. The text on `then`
> was written while RFC-0258 was under review. Not scheduled.

## Summary

The parts of function composition left out of RFC-0258's operator: a method `f.then(g)`, a fallible sibling over
user-defined `Try` types, and spreading a tuple result into the parameters of the next stage.

## Motivation

A method can be found by completion, chained after other methods and implemented by libraries. `?` covers `Result` and
`Option`; user-defined fallible types need RFC-0190. A stage that returns a tuple cannot feed a function of several
parameters without a closure.

---

## 1. Where `then` lives

A generic composition that keeps the capability of its operands returns a wrapper over their types:

```metel
struct Composed<F, G, Mid> { first: F, second: G }
```

`Composed` implements `CallOnce`, `CallMut` and `Call` by three conditional impls, each requiring the same level of
both operands (GAP-FUNCTIONS-008). `Mid`, the intermediate type, is a parameter of the wrapper so that the impls are
determined by the type. With RFC-0232 the wrapper can be stored where a written function type is expected.

Four homes for the operation:

| Home | Keeps capability | Takes user callables | Obstacles |
|---|---|---|---|
| A. Compiler-provided `then` on written function types | by a compiler rule | only after coercion to a written type | a special case in the compiler |
| B. Default method on `CallOnce` | yes | yes | **ruled out**, see below |
| C. Free functions over written function types | one function per qualifier | by coercion, once RFC-0232 is implemented | no method syntax; no single signature |
| D. A separate aspect with `then`, implemented for every `F: CallOnce` | yes | yes | direct calls to blanket methods are not supported (metel-core#2185) |

**B is ruled out.** `then` has its own type parameters, so it is excluded from an object's vtable. An object then does
not supply the full interface of the aspect and does not satisfy a bound on it
([dyn-aspect, legality-3](../../reference/spec/declarations/aspects/dyn-aspect.md#spec.declarations.aspects.dyn-aspect.legality-3)).
RFC-0232 makes every written function type an object over a callable aspect, so adding `then` to `CallOnce` would stop
every function value from satisfying a `CallOnce` bound. The same applies to any generic method on a callable aspect.

**C works today** for `fun` and `once fun` operands:

```metel
fun compose<A, B, C>(f: fun(A): B, g: fun(B): C) -> fun(A): C { [f, g] |x: A| -> C { g(f(x)) } }
```

**D** leaves the callable aspects unchanged and needs no compiler rule for composition:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
aspect Then<..Args, Ret> {
    fun then<C, G: CallOnce<.{ .0: Ret }, C>>(self, g: G) -> Composed<Self, G, Ret>;
}

extend<..Args, Ret, F> F: Then<Args, Ret> where F: CallOnce<Args, Ret> {
    fun then<C, G: CallOnce<.{ .0: Ret }, C>>(self, g: G) -> Composed<F, G, Ret> { Composed(first = self, second = g) }
}
```

Probes of reduced, one-argument versions of D and of the wrapper found:

| Behaviour | Result | Tracked |
|---|---|---|
| Calling `then` through the blanket impl directly | "no method", for any blanket method | metel-core#2185 |
| Calling a composed value directly | `T0001` on an impl parameter | metel-core#2286 |
| The wrapper under `--move-check`, with `then` written per type | `I0011` | metel-core#2283 |
| `then` written per type, chained, result passed to a bounded function | works without `--move-check` | |

metel-core#2185 reports the failure of such a call through a bound and leaves direct calls as a separate question, so D
may need a language decision as well as fixes.

A default method whose bound mentions an aspect parameter also fails (metel-core#2285); D as written does not depend
on it. A type with two callable signatures has two `Then` instances, so `then` on it would be ambiguous
(GAP-FUNCTIONS-009).

---

## 2. Meaning

`f.then(g)` calls `f`, then `g` with its result. It should mean the same closure as `f >-> g` (RFC-0258 section 1), so
that its result is as capable as the closure would be. The wrapper types above are one way to get that from a library.
`then` is an ordinary identifier after a `.`, so it needs no grammar.

## 3. Fallible composition over user-defined types

`?` on a stage of `>->` covers what `?` accepts. Once RFC-0190 gives user types `Try` and `FromResidual`, a chain accepts
them with no change. A method form needs a name, `try_then` being proposed since `Result::and_then` already means
something else.

## 4. Tuple results

RFC-0258 passes a stage's result as one argument. Spreading a tuple into several parameters has to say what happens
when the next stage takes one tuple parameter; RFC-0256 owns explicit argument expansion.

## Interactions

- **RFC-0161 and RFC-0232:** the callable aspects give the capability of a composition.
- **RFC-0228:** a type argument that appears only in a bound and in a result stays unresolved even with one impl.
- **RFC-0238 and RFC-0094:** generating a wrapper's implementations instead of writing them (GAP-FUNCTIONS-008).
- **RFC-0190:** `Try` and `FromResidual`.
- **RFC-0256:** argument expansion.
- **RFC-0258:** the operator this adds to.

## Open questions

1. Where does `then` live: A, C or D above, or C first and D once direct blanket calls are supported and
   metel-core#2185, #2286 and #2283 are fixed? Is `then` the right name?
2. How do `copy` and linear operands compose through a library wrapper?
3. Is a fallible method needed beside `?` on a stage, and is `try_then` its name?
4. Should a tuple result ever spread, and how is that written?

## Review notes (2026-12-03)

Free functions over written function types (home C) need one name per qualifier, such as `compose`, `compose_var` and
`compose_once`, because generic functions cannot be overloaded: two generic `compose` functions differing in `fun` and
`once fun` are rejected with `T0002`, "overloaded function `compose` cannot be generic". The `fun` and `once fun` forms
each work on their own, and `inc |> compose(inc)` works with the `fun` form. A `var` form was not tried.

---

## Decision

**Outcome:** *(pending)*
