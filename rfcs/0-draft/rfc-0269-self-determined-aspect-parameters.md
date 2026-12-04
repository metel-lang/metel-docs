---
id: rfc-0269
title: "Determined Aspect Parameters"
date: '2026-12-03'
status: draft
bucket: extended
---

> **Set aside (2026-12-03, language owner).** The first version let the implementing type determine every parameter of
> an aspect.

> **Rewritten (2026-12-03, language owner).** Taken up again around a narrower rule: the implementing type and the other
> arguments determine the marked parameters.
> After an adversarial review the same day, only different keys allow different values, every impl parameter must be
> fixed by the key, and objects and recursive proofs are covered.
> After a second review, only standard-library aspects may mark a parameter, associated types take no part in fixing
> or in determined arguments, and lookup is stated for objects, coercions and exact bounds.
> A third review found no high-severity problem and three smaller ones, since fixed: callable objects take no blanket
> implementation, the recursion limit fails one branch, and the projection ban is on written implementations.

## Summary

A standard-library aspect may mark parameters as *determined*. For one implementing type and one choice of the other
arguments, a determined parameter has at most one value. The compiler can then find that value from an implementation
instead of requiring it to be written. The callable aspects mark their result.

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

**Only an aspect declared in the standard library may mark a parameter.** On any other aspect the mark is an error, as
for the `derived` mark of a requirement. The spelling is provisional. The implementing type and the unmarked arguments
are the aspect's **key**. A type may still implement a callable aspect at several argument rows.

### 2. Coherence

**Only different keys allow different values.** Two implementations of an aspect with determined parameters whose keys
can be equal overlap (`T0015`), unless both of these hold:

- RFC-0060 and RFC-0081 would accept them as they stand; and
- their determined arguments are the same types once the keys are made equal. A parameter fixed by a bound counts as
  the same only when both implementations fix it by the same bound on the same subject.

So negative bounds and negative implementations may still separate two implementations that agree, and may never
separate two that disagree. Positive bounds that require different values separate nothing.

```metel
extend Offset: Call<.{ .0: i64 }, i64> { .. }
extend Offset: Call<.{ .0: String }, String> { .. }     // accepted: another key
extend Offset: Call<.{ .0: i64 }, String> { .. }        // T0015: a second value for one key

extend<T: Mark> Wrap<T>: CallOnce<(), i64> { .. }
extend<T: !Mark> Wrap<T>: CallOnce<(), String> { .. }   // T0015: negative bounds do not separate values
```

For this test an associated-type projection in a key can be equal to any type.

A negative implementation keeps its meaning under RFC-0228: it removes the one identity it names. `extend X: !A<K, R>`
removes that identity for `X` and does not let `X` implement `A<K, S>`, for another `S`, beside a blanket
implementation of `A<K, R>`. `extend X: !A<K, S>` leaves `X: A<K, R>` as it was. Negative bounds likewise test an exact
identity.

An aspect whose requirements give one key of a required aspect two values is an error at its declaration.

### 3. What an implementation must fix

In an implementation of an aspect with determined parameters, **every impl parameter** must be fixed by the key,
whether or not it appears in a determined argument.

A parameter is fixed if it occurs in the implementing type or an unmarked argument in a position from which it can be
read back. A position under an associated-type projection is not one, since two types may give the same projection. A
parameter is also fixed if it is read back from a determined argument of a positive bound, on an aspect with determined
parameters, whose subject and key use only fixed parameters. The fixed parameters are the least set closed under these
two rules, taken after type aliases are expanded.

**Associated types take no part.** In a written implementation, an associated type equated in a bound fixes nothing,
and neither a determined argument nor the subject or arguments of a bound that fixes a parameter contains an
associated-type projection. A value read through a projection depends on an implementation that this test does not
check. The restriction is on written implementations only. The compiler's implementations for written function types and
callable objects carry the result the type states, projection or not, so `f: fun(): T::Item` satisfies
`Call<(), T::Item>`.

```metel
extend<T> Id: CallOnce<.{ .0: T }, T> { .. }                    // accepted: `T` is in the key
extend<T> Id: CallOnce<(), T> { .. }                            // error: nothing fixes `T`
extend<T: Source> Id: CallOnce<.{ .0: T::Item }, i64> { .. }    // error: `T::Item` does not fix `T`
extend<T: Source> Wrap<T>: CallOnce<(), T::Item> { .. }         // error: a projection in a determined argument
extend<T, A> Wrap<T>: CallOnce<(), i64> where T: CallOnce<A, i64> { .. }     // error: nothing fixes `A`
```

In `Compose` above, `A` is in the key, the bound on `F` then fixes `B`, and the bound on `G` fixes `C`.

### 4. Determination

When the implementing type and the unmarked arguments of an obligation are known, the determined arguments are taken
from the one implementation or bound that applies to that key. If none applies, the obligation fails (`T0012`).

An implementation whose type or arguments cannot match an obligation is discarded before any of its bounds is proved.
A bound that names every argument, positive or negative, asks about that exact identity.

The implementing type is taken as it stands. No coercion, such as that of an array to a view (RFC-0177), is chosen in
order to find an implementation of an aspect with determined parameters.

A key is never chosen from the implementations that exist. While part of it is unknown, nothing is determined, and
literals take their types as they do without this rule. A key still unknown when inference ends is `T0002`.

In a generic body, bounds on one key share their determined arguments. Bounds that require two different values for one
key, whether concrete types or declared parameters, are an error at the declaration.

An object type supplies its aspect and the required aspects at the arguments it names, where it satisfies a bound on
them: an object that lacks a method of the aspect's interface does not (`dyn-aspect.legality-3`). A blanket
implementation of an aspect with determined parameters does not apply to an object type at a key that the object
supplies. No blanket implementation of a callable aspect applies to a callable object or a written function type at any
key: such a value has only the signature its type states.

### 5. Recursive proofs

The proof of an obligation is inductive. A branch that returns to an obligation already being proved proves nothing,
and that failure does not satisfy a negative bound.

A branch that exceeds the compiler's recursion limit is undecided. An implementation with a condition that is false is
rejected whatever its other conditions do, and an implementation proved to apply settles the obligation. The limit is an
error only where the obligation cannot be decided without the undecided branch. An undecided branch never satisfies a
negative bound. The outcome does not depend on the order in which implementations or their conditions are tried. Cycles
through negative bounds are not specific to this proposal (metel-core#2284).

---

## Interactions

- **RFC-0228** (integrated). Impl identity by all arguments stays, and so does the meaning of a negative impl or bound.
  This adds an overlap condition and one source of inference, for aspects that opt in. All implementations at keys that
  can be equal agree on the determined arguments, and those arguments are read from the key alone. So an implementation
  added elsewhere can make a bound stop holding, as a negative bound allows today, but cannot give a key another value.
- **RFC-0060** (implemented) and **RFC-0081** (negative impls). Section 2 adds a condition to the overlap test and
  stays local to the two implementations.
- **RFC-0177** (structural coercion). Section 4 chooses no coercion for these aspects.
- **RFC-0213** (super-aspects). A requirement carries the same arguments. Implementations of a requiring aspect that
  would need two values for one key of a required aspect cannot both have it.
- **RFC-0161** (integrated). The three callable aspects would mark `Ret`. This closes GAP-FUNCTIONS-014 and narrows
  GAP-FUNCTIONS-009. Written function types already have one result for their parameters.
- **RFC-0232** (integrated). Objects name every argument, so object types are unchanged.
- **RFC-0258** (under review). A composition wrapper needs no parameter for the intermediate type.
- **RFC-0082** (associated types). Another way to state one value per key, with the value written in the
  implementation. RFC-0161 records why it was not used.

Of the standard library's aspects, only the three callable ones mark a parameter.

---

## Non-goals

- Marking parameters of user aspects. Their blanket implementations, objects and views interact with determination in
  more ways than the callable aspects do. A later design, with existential types (RFC-0252) or compile-time evaluation,
  may open it.
- Reading a determined value from an associated type.
- Inferring unmarked arguments from an implementing type.
- Direct method calls through conditional or blanket implementations (metel-core#2185, #2286).
- Impl parameters that appear only in bounds on aspects without determined parameters (metel-core#2283).

---

## Alternatives considered

- **The implementing type determines every parameter** (the first version). It also infers argument types from a
  callable, and forbids a type from being callable with two argument rows. It is the case of this proposal in which
  every parameter is marked.
- **Any aspect may mark a parameter.** Two reviews found interactions with blanket implementations, objects with
  generic methods, array views and associated types.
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
4. **The recursion limit** for determination through chains whose types grow: whether the language fixes a value.
---

## Decision

**Outcome:** *(pending)*
