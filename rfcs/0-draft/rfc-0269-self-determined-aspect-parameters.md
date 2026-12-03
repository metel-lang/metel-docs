---
id: rfc-0269
title: "Self-Determined Aspect Parameters"
date: '2026-12-03'
status: draft
---

> **Set aside (2026-12-03, language owner).** Kept as a record of the reasoning; not proposed for review. Limiting a type to one signature is left open (GAP-FUNCTIONS-009, RFC-0228).

## Summary

An aspect may declare that the implementing type determines its parameters. A type then implements it at one choice of
arguments at most, and the arguments can be inferred from the type.

---

## Motivation

Aspect parameters distinguish implementations (RFC-0228): a type may implement `Step<i64, String>` and
`Step<i64, boolean>`. Some aspects are meant to have one. A callable has one signature, and a wrapper over two
callables relies on it:

```metel
extend<A, B, R, F, G> Compose<F, G>: Step<A, R> where F: Step<A, B>, G: Step<B, R> { .. }
```

`B` appears only in the bounds. If `F` and `G` each offer two choices, `Compose<F, G>: Step<A, R>` has two bodies.
Today that is accepted and fails during construction (metel-core#2283).

An associated type expresses "one per type", but its value is written in the implementation. An aspect whose weaker
implementations are supplied by a stronger one (RFC-0267) gives the implementer nowhere to write it.

---

## Proposal

### 1. The declaration

```metel
aspect CallOnce<..Args, Ret> determined { .. }
```

The spelling is provisional. It covers all of the aspect's parameters.

### 2. Coherence

Two implementations of a determined aspect overlap when their implementing types can be the same, whatever their
aspect arguments (`T0015`). Bounds that make the implementing types disjoint still do.

Every impl parameter occurring in the aspect arguments of an implementation must be determined by the implementing
type: it occurs there, or it is an argument of a determined aspect in a bound on something already determined.

```metel
struct Id {}
extend<T> Id: CallOnce<.{ .0: T }, T> { .. }     // error: `Id` does not determine `T`

struct Box2<F> { inner: F }
extend<A, R, F> Box2<F>: CallOnce<A, R> where F: CallOnce<A, R> { .. }     // `F` determines `A` and `R`
```

### 3. Inference

Given a type and a determined aspect, its arguments are fixed: they are taken from the one implementation or bound
that applies, without needing them to be named at the use. This also determines impl parameters that appear only in
bounds, as `B` above.

### 4. Aspects that require a determined aspect

If `Sub` requires `D<P>` for a determined `D`, a type implementing `Sub` implements `D` at one choice of `P`, so
implementations of `Sub` that differ in `P` would require two and are rejected. `Sub` does not need the declaration
for this, and inference through `Sub` follows the requirement.

---

## Interactions

- **RFC-0228** (integrated). Impl identity by aspect arguments stays the rule for every other aspect.
- **RFC-0060** (implemented). Section 2 adds to the overlap test.
- **RFC-0082** (associated types). Another way to state one value per type; unchanged.
- **RFC-0267** (draft). A supplied implementation takes its arguments from the `requires` clause, so the two compose.
- **RFC-0161** (under review). `CallOnce` is determined.

No existing aspect gains the declaration.

---

## Non-goals

- Declaring `Iterable` or any existing aspect determined.
- Impl parameters that appear only in bounds on aspects that are not determined (metel-core#2283).

---

## Alternatives considered

- **Associated types.** See Motivation. Supplying a super-aspect with an associated type is excluded by RFC-0267
  section 4.
- **Several signatures, with ambiguity reported.** Allows overloading, and makes every wrapper over two such values
  possibly ambiguous, found only where its types are concrete.
- **A rule for the callable aspects.** A compiler special case for something any aspect may want.

| Language | One value per implementing type |
|---|---|
| Rust | associated types; no declaration on parameters |
| Haskell | functional dependencies |

---

## Open questions

1. **Spelling.**
2. **Some parameters only.** Should an aspect be able to say that `Self` and some parameters determine the others?
3. **Termination** of inference through chains of determined bounds.

---

## Question held for this RFC

A result type that a generic function names only in a callable bound and its return is `T0002` without an annotation
(GAP-FUNCTIONS-014).

---

## Decision

**Outcome:** *(pending)*
