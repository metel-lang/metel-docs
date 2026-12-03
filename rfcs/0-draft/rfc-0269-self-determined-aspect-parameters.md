---
id: rfc-0269
title: "Determined Aspect Parameters"
date: '2026-12-03'
status: draft
---

> **Set aside (2026-12-03, language owner).** The first version let the implementing type determine every parameter of
> an aspect.

> **Rewritten (2026-12-03, language owner).** Taken up again around a narrower rule: the implementing type and the other
> arguments determine the marked parameters.

## Summary

An aspect may mark parameters as *determined*. For one implementing type and one choice of the other arguments, a
determined parameter has at most one value. The compiler can then find that value from an implementation instead of
requiring it to be written. The callable aspects mark their result.

---

## Motivation

RFC-0228 distinguishes implementations by all of an aspect's arguments, and does not infer an argument from the
implementations a type has, even when it has one. A result named only in a bound is therefore unresolved:

```metel
fun apply<A, R, F: Call<.{ .0: A }, R>>(f: F, x: A) -> R { f(x) }

let r := apply(offset, 1);          // T0002 today
let r: i64 := apply(offset, 1);     // accepted
```

The same freedom lets a wrapper have two bodies:

```metel
extend<A, B, C, F, G> Compose<F, G>: CallOnce<.{ .0: A }, C>
where F: CallOnce<.{ .0: A }, B>, G: CallOnce<.{ .0: B }, C> { .. }
```

`B` appears only in the bounds. If `F` may return two types for one `A`, the choice is open, and today the program is
accepted and fails during construction (metel-core#2283). A callable has no use for two result types at the same
arguments.

---

## Proposal

### 1. The declaration

```metel
aspect CallOnce<..Args, determined Ret> { fun call_once(self, args: .{ Args }) -> Ret; }
aspect CallMut<..Args, determined Ret> requires CallOnce<Args, Ret> { .. }
aspect Call<..Args, determined Ret> requires CallMut<Args, Ret> { .. }
```

The spelling is provisional. The implementing type and the unmarked arguments are the aspect's **key**. A type may
still implement a callable aspect at several argument rows.

### 2. Coherence

Two implementations of an aspect with determined parameters overlap (`T0015`) when their keys can be equal for some
instantiation, whatever their determined arguments. What makes two implementations disjoint under RFC-0060 still does,
applied to the keys. Positive bounds that require different determined values do not make them disjoint.

```metel
extend Offset: Call<.{ .0: i64 }, i64> { .. }
extend Offset: Call<.{ .0: String }, String> { .. }     // accepted: another key
extend Offset: Call<.{ .0: i64 }, String> { .. }        // T0015: a second result for one key
```

A negative implementation does not allow a second value for a key. Where a blanket implementation gives a key one
value, `extend X: !A<..>` may remove the key for `X`, and `X` may not then implement it with another value.

### 3. What an implementation must fix

Every impl parameter that occurs in a determined argument must be fixed by the key. A parameter is fixed if it occurs
in the implementing type or an unmarked argument, or if it is a determined argument, or an associated type equated, in a
positive bound whose subject and key use only fixed parameters. The set is the least one closed under this rule.

```metel
struct Id {}
extend<T> Id: CallOnce<.{ .0: T }, T> { .. }             // accepted: `T` is in the key
extend<T> Id: CallOnce<(), T> { .. }                     // error: nothing fixes `T`
```

In `Compose` above, `A` is in the key, the bound on `F` then fixes `B`, and the bound on `G` fixes `C`.

### 4. Determination

When the implementing type and the unmarked arguments of an obligation are known, the determined arguments are taken
from the one implementation or bound that applies to that key. If none applies, the obligation fails (`T0012`).

A key is never chosen from the implementations that exist. While part of it is unknown, nothing is determined, and
literals take their types as they do without this rule. A key still unknown when inference ends is `T0002`.

In a generic body, bounds on one key share their determined arguments. Two bounds that require different concrete values
for one key are an error at the declaration.

The proof of an obligation is inductive: a chain of bounds that returns to the same obligation proves nothing.

---

## Interactions

- **RFC-0228** (integrated). Impl identity by all arguments stays. This adds an overlap condition and one source of
  inference, for aspects that opt in. Adding an implementation still cannot change what another program point infers:
  one at the same key is rejected, and one at another key does not apply.
- **RFC-0060** (implemented). Section 2 extends the overlap test and stays local to the two implementations.
- **RFC-0081** (negative impls). Section 2 restricts overriding a blanket implementation.
- **RFC-0213** (super-aspects). A requirement carries the same arguments. Implementations of a requiring aspect that
  would need two values for one key of a required aspect cannot both have it.
- **RFC-0161** (integrated). The three callable aspects would mark `Ret`. This closes GAP-FUNCTIONS-014 and narrows
  GAP-FUNCTIONS-009. Written function types already have one result for their parameters.
- **RFC-0232** (integrated). Objects name every argument, so object types are unchanged.
- **RFC-0258** (under review). A composition wrapper needs no parameter for the intermediate type.
- **RFC-0082** (associated types). Another way to state one value per key, with the value written in the
  implementation. RFC-0161 records why it was not used.

No existing aspect gains a determined parameter.

---

## Non-goals

- Inferring unmarked arguments from an implementing type.
- Direct method calls through conditional or blanket implementations (metel-core#2185, #2286).
- Impl parameters that appear only in bounds on aspects without determined parameters (metel-core#2283).

---

## Alternatives considered

- **The implementing type determines every parameter** (the first version). It also infers argument types from a
  callable, and forbids a type from being callable with two argument rows. It is the case of this proposal in which
  every parameter is marked.
- **Determination for written function types only.** A compiler special case that leaves user callables unresolved.
- **Infer from a sole implementation, for every aspect.** Adding an implementation elsewhere could break calls.
- **An associated result type.** Not implementable today (metel-core#2288 to #2292), and objects would need to state it.

| Language | One value per key |
|---|---|
| Rust | associated types; the `Fn` traits' `Output` is one |
| Haskell | functional dependencies |

---

## Open questions

1. **Spelling.**
2. **Argument types of a written function type.** `apply(narrow, 1)`, with `narrow: fun(i32): i32`, gives the literal its
   default type and then fails, because the argument is part of the key. A parameter of the written type `fun(A): R`
   infers `i32`. Is that difference acceptable?
3. **Unannotated closures.** Does a bound give a closure literal its parameter types before the result is determined
   (RFC-0262)?
4. **Termination** of determination through chains whose types grow.

---

## Decision

**Outcome:** *(pending)*
