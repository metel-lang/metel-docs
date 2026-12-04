---
id: rfc-0267
title: "Aspect-Supplied Super-Aspect Implementations"
date: '2026-12-03'
status: draft
bucket: undecided
---

> **Set aside (2026-12-03, language owner).** Kept as a record of the reasoning; not proposed for review. Writing the weaker callable implementations is left to authors (GAP-FUNCTIONS-008, RFC-0238).

## Summary

An aspect may supply the implementation of one of its direct super-aspects. Wherever the stronger aspect holds for a
type, the supplied implementation is that type's implementation of the super-aspect. A written implementation of the
super-aspect serves only the remaining cases.

This is a narrow exception to the ban on specialization (RFC-0060 section 7). Priority comes from a declared
`requires` edge, between exactly two candidates, and never from comparing the bounds of arbitrary implementations.

---

## Motivation

Some aspects determine their super-aspects: whatever can be called repeatedly through shared access can also be
called with exclusive access, and can be called once. RFC-0161 states those as three aspects, one per receiver. Today a
type that supports the strongest writes all three, and nothing keeps them consistent.

A blanket implementation, `extend<F> F: Weak where F: Strong`, writes the weaker one once and keeps it consistent, but
it overlaps every other implementation of `Weak`. A wrapper that should be as capable as the value it holds then needs
implementations made disjoint with negative bounds. For a composition of two callables that is five declarations, and
a generic proof of the weakest level needs a nested case split on both parameters. With the rule below it is three
declarations, each proved by itself.

---

## Proposal

### 1. Supplying an implementation

```metel
aspect CallMut<..Args, Ret> requires CallOnce<Args, Ret> {
    fun call_mut(&var self, args: .{ Args }) -> Ret;

    default extend CallOnce<Args, Ret> {
        fun call_once(self, args: .{ Args }) -> Ret {
            var me := self;
            me.call_mut(args)
        }
    }
}
```

This needs `requires` to take aspect arguments, which it does not today: `requires D<P>` requires the implementation
of `D` at `P`.

The spelling is provisional. The block names a direct super-aspect, with its arguments, and implements all of its
methods. Its body is checked once, against `Self` bounded by the declaring aspect, as a default method is. It
implements that one super-aspect; a longer chain is covered by each aspect supplying its own next step.

**The aspect and the super-aspect are declared in the same module.** Otherwise a local aspect could require a foreign
one and supply its implementation, replacing behaviour for types and aspects the declaring module owns neither of,
including through a blanket implementation.

### 2. Which implementation a type has

Let `S` be supplied by `Sub`. For every implementation of `Sub` for a type `X` under bounds `C`, written or itself
supplied, so that a chain follows:

- `X` implements `S` under `C`, and the supplied implementation is the one used;
- the requirement that `Sub` has a coherent implementation of `S` is met;
- a written implementation of `S` for `X` is used only where `X: Sub` does not hold;
- a written implementation of `S` that could never be used, because its bounds entail that `X: Sub` holds, is an error.

```metel
struct Logged<F> { inner: F }

extend<..A, R, F> Logged<F>: CallOnce<A, R> where F: CallOnce<A, R> { .. }
extend<..A, R, F> Logged<F>: CallMut<A, R>  where F: CallMut<A, R>  { .. }
```

With `F: CallMut`, `Logged<F>` has the supplied `CallOnce`, which calls its written `call_mut`. With `F` only
`CallOnce`, it has the written `CallOnce`. A simple type writes the stronger implementation alone, and writing the
weaker one beside it is the unreachable case.

### 3. Proofs and selection

A generic proof of `X: S` may use the written implementation: from `F: CallOnce` alone, `Logged<F>: CallOnce` holds.
Which body runs is decided by the concrete types, never by what the surrounding generic code knows: when
`Logged<F>` is called once from code that only knows `F: CallOnce`, and `F` is instantiated with a type that has
`CallMut`, the supplied implementation runs. The same holds for a value erased inside such code.

A negative bound `X: !S` holds only when no written and no supplied implementation applies. A negative implementation
of `S` for a type that implements `Sub` contradicts the requirement and is an error.

### 4. Limits

- Whether `X: Sub` holds may not depend on an origin or a brand. Selection must give one answer before and after those
  are erased.
- A super-aspect with an associated type cannot be supplied. Two candidates that bound it differently would let
  generic code assume the wrong type.
- Two aspects that supply the same super-aspect cannot both be implemented where they could apply to one type
  (`T0015`).
- Every other overlap remains an error. Nothing here compares two written implementations.

---

## Interactions

- **RFC-0060** (implemented). Section 7 gains this one exception.
- **RFC-0213 and RFC-0235** (super-aspects). `spec.declarations.aspects.super-aspects.legality-3` says the compiler
  does not manufacture a super-aspect implementation from the implementation of a sub-aspect. Here the sub-aspect's
  declaration does.
- **RFC-0097** (bare-parameter blanket implementations). A blanket implementation of `Sub` carries the supplied `S`
  with it.
- **RFC-0161** (integrated). The first user.
- **RFC-0241** (under review). Its open question on compiling generics is narrowed: monomorphization satisfies
  section 3 directly; passing method tables must choose the table where the type is concrete.

---

## Non-goals

- Specialization by comparing bounds or types.
- Overriding a supplied implementation, even with an equivalent faster one.
- Supplying implementations of aspects that are not direct super-aspects.

---

## Alternatives considered

- **Overridable defaults**, used only where nothing is written. Needs no exception to the specialization ban for
  wrappers, but the implementations of one type may disagree.
- **Blanket implementations**, with wrappers made disjoint by negative bounds and a checker that proves obligations by
  cases. Keeps every overlap illegal, but needs 2n+1 implementations for a type holding n such values, a nested case
  search in proofs, and an overlap check that reasons through blankets. Which body runs is still known only for
  concrete types.
- **Blanket implementations alone.** A type holding such a value can offer one level only.
- **General specialization.** Rejected by RFC-0060, and not needed here.

---

## Open questions

1. **Spelling** of the supplying block.
2. **Associated types.** Is there a form that allows them where both candidates must bind them equally?
3. **Two suppliers.** Is rejecting them enough, or does a type need a way to choose?
4. **The unreachable test.** Section 2 states it by entailment. Confirm it is decidable with negative bounds.

---

## Decision

**Outcome:** *(pending)*
