---
id: rfc-0274
title: "Existential Types"
date: '2026-12-04'
status: under-review
bucket: core
updated: '2026-12-21'
tracking: 'https://github.com/metel-lang/metel-core/issues/2453'
---

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15)

## Summary

An existential type describes a value together with a type that only its creator knows. The creator chooses the hidden
type and proves some facts about it. A user opens the value, gets a fresh name for the hidden type, and can use exactly
those facts.

```metel
exists<T: Shape> T                                   // some shape
exists<T: Send> .{ .state: T, .step: fun(&var T) }   // a state, and a function that fits it
```

Aspect objects (`dyn Shape`) and written function types are special cases: one hidden type, one aspect. This RFC gives
the general rules, so that those two need none of their own. All syntax is illustrative. Nothing here is accepted or
implemented.

## Motivation

1. **Three features hide a type, each with its own rules.** `dyn Aspect` (RFC-0008), marker aspects on an object
   (RFC-0266) and written function types (RFC-0232 section 4) differ in consuming calls, in conversions and in `Copy`.
   GAP-DECLARATIONS-008 records that user aspects have none of the rules the callable aspects have.
2. **Facts about the same hidden value cannot be combined.** A callback that can be called and also traced by a
   collector needs two aspects with methods. `dyn` allows one.
3. **Several fields cannot share one hidden type.** A state and the function that updates it have to be packed as one
   object with a purpose-made aspect.
4. **The kernel needs it.** RFC-0241 describes `dyn` as an existential package. Aspect evidence, `dyn` and closures can
   then be checked by one set of rules.

---

## 1. The type

`exists<T: B1 + B2> Body` binds a type parameter `T` in `Body`. The bounds are ordinary bounds: aspects, super-aspects,
negative bounds. `Body` is any type, and `T` may occur several times in it.

Two existential types are equal when they are equal up to the names of their parameters. The order of the bounds does
not matter.

**A hidden parameter can be a brand.** `exists<'b> Arena<'b>` hides a brand: an identity that has no values, no size and
no evidence (RFC-0291, RFC-0076). Opening it gives a fresh brand by the rules of section 3, and RFC-0291 opens one at a
`let`, naming it after the binding. A brand is RFC-0067's opened anchor, written `'name`; code that is generic over one
is compiled once, since it carries nothing to compile against. Packing may hide an anchor only by RFC-0067 section 3,
rule 4: it was opened in the packing body, and no other value that mentions it is live after the pack.

## 2. Packing

Packing chooses the hidden type, checks every bound for it and stores the evidence: the implementations that were
selected at that place. A later opening uses these implementations and selects nothing again.

```metel
let shape: exists<T: Shape> T := pack circle;
```

The hidden type can be an existential itself, or a type parameter of the function that packs.

## 3. Opening

```metel
open shape as <T> value {
    print(value.area().to_string());    // `T: Shape` is known here, and nothing else about T
}
```

1. **`T` is fresh.** It is equal only to itself, and it is not an inference variable.
2. **`T` cannot leave the block**, neither in the result nor through an assignment. A result that mentions it can be
   packed again.
3. **Opening twice gives two types,** even for the same value. Uses that rely on the same type belong in one block. Two
   anchors opened from the same value through shared references are two names that may reach one owner, so they are not
   counted as distinct (RFC-0290 section 3, RFC-0245 rule 9); anchors opened by value or through `&var` are.
4. **Nothing more can be learned.** There is no downcast and no run-time test of the hidden type.

Opening follows the way the value is accessed:

| Access | Result |
|---|---|
| by value | `Body` with `T` in it. The existential is consumed, and the block owns the parts |
| `&` | a shared reference to `Body` |
| `&var` | an exclusive reference to `Body`. The hidden type can be changed in place, and not replaced by another type |

The last row relies on the reference being exclusive. If another path could store a value with another hidden type while
the block runs, `T` would describe the wrong value. So an existential that can be changed through shared access (RFC-0281)
must not be opened in place. It is taken out first, or replaced as a whole.

## 4. Ownership

- **Destruction.** An owning existential always knows how to destroy its parts. That needs no bound.
- **Linear values.** Packing a value of a linear type needs a linear existential, and the obligation moves with it. An
  existential may be discarded only when its bounds say `T: Discard` (RFC-0089), or when it owns nothing of type `T`.
- **`Copy` and `Clone`.** The existential has them when the retained facts give them for `Body`, except that an
  existential that hides an anchor has neither (RFC-0067 section 3, rule 4): a copy would give two owned openings, two
  distinct names, for one owner. Copying copies the
  hidden value. It never copies only the pointer to it.
- **Consuming calls.** A method that takes `self` is called on the value that opening by value gives. The rule of RFC-0232
  for `call_once` follows from this.

## 5. Two kinds of borrowed existential

These are different types:

```metel
&var (exists<T: Shape> T)     // a reference to a slot that can hold any shape
exists<T: Shape> &var T       // a reference to a value of one hidden type
```

Through the first, a holder may store another shape. So only a slot of that type can be lent as one. The second can be made
from a borrow of any concrete shape, without allocation, and a holder cannot put a different type there. Today
`&var dyn Shape` has to serve as both, which is the reason for rule 10 of RFC-0232 and for GAP-FUNCTIONS-013.

The existential keeps the origin and the access of the borrow it contains. Packing never makes a loan longer. Its
anchors, written as outlives bounds on the hidden type (`where F: '(s)`, RFC-0067 section 5), are that origin, and no
conversion removes them (section 6).

## 6. Conversions

An existential converts to one with fewer facts: it drops an aspect bound, or replaces a bound by a super-aspect. An
outlives bound is not dropped, because it carries the hidden value's loans; it may only be replaced by one that admits
more loans. The hidden
value does not change. Owned values and shared references convert. An exclusive reference to the slot does not, because
the holder could store a value without the dropped fact. Evidence is never added.

An existential given as a type argument converts the same way where the generic type holds that parameter by value
and does not also use it as a function parameter: `List<exists<T: A + B> T>` converts to `List<exists<T: A> T>`. The
representation does not change, so no element is touched. An owned value and a shared reference convert; an exclusive
reference does not. This is the rule `spec.functions.callable-types.legality-6` already gives function types, stated for
every existential (RFC-0286).

Where `dyn` coerces today, packing stays implicit. Whether packing is implicit in any other place is open.

## 7. What becomes a special case

| Today | As an existential |
|---|---|
| `dyn A` | `exists<T: A> T`, stored behind a pointer |
| `&dyn A` | `exists<T: A> &T` |
| `&var dyn A`, `A` not a callable aspect | `exists<T: A> &var T` |
| `&var dyn C`, `C` a callable aspect | `&var (exists<T: C> T)`, a slot (RFC-0232 rule 10) |
| `dyn A + M` (RFC-0286) | one more bound |
| `fun(X): Y` (RFC-0232) | `exists<T: Call<.{ .0: X }, Y>> T` |
| `copy fun(X): Y` | the same with `+ Copy` |

The written forms stay. They are the short way to write the common cases, and their meaning comes from this table.

## 8. Representation

A hidden type has no size that the user of the value knows. An existential that holds `T` directly needs a pointer to it,
or a stated way to store values of any size. One that holds only references to `T` does not. Evidence is passed as a
table of functions. Whether two aspects use one table or two is not visible to a program.

A generic function cannot be compiled separately for a hidden type. So calling one on an opened value needs a version
that receives the evidence as an argument. `dyn` avoids this today by excluding generic methods
(`spec.declarations.aspects.dyn-aspect.legality-3`).

---

## Tests for the design

Each of these needs a clear answer before acceptance:

1. A list of shapes of different types.
2. A state and a function over it, used together after opening.
3. The function of one value applied to the state of another: rejected.
4. The hidden type in a result: rejected, and accepted when packed again.
5. A linear payload that is consumed after opening, and one that is forgotten: rejected.
6. A callback with `Call` and a tracing aspect. One that cannot be traced is rejected when packed.
7. A `&var` borrow of a user callable passed where a function type is expected.
8. An existential that contains a borrow and would outlive the owner: rejected.

## Interactions

- **RFC-0008, RFC-0266, RFC-0232.** Section 7. Their accepted rules stay until this RFC is accepted.
- **RFC-0252** (opaque types). An opaque type has one representation for the whole program, chosen by its module. An
  existential can have a different one in each value. Both check stated facts about a hidden type.
- **RFC-0275** (closure environments). The hidden type of a function value is its environment.
- **RFC-0237** (aspects as comptime values). `Dynamic<Shape>` can be a library type when an aspect can be an argument:
  `type Dynamic<A: Aspect> := exists<T: A> T`. This RFC does not need it.
- **RFC-0089, RFC-0147.** Linearity, `Discard` and destruction.
- **RFC-0067, RFC-0122, RFC-0159.** Origins and loans of section 5; brands are RFC-0067's opened anchors (its section 3), which
  hold no loans and are the only anchors an existential may hide.
- **RFC-0291, RFC-0076.** Brands are hidden parameters of existentials (section 1); RFC-0291's freshness and scope rules
  are rules 1 and 2 of section 3.
- **RFC-0265, RFC-0270.** They need a method that is generic only over rows on a hidden value (question 5).

## Non-goals

Downcasts, reflection on a hidden type, implicit opening at any generic call, and inference of existential types.

## Alternatives considered

1. **Extend `dyn` aspect by aspect.** Consuming calls, upcasts, `Copy` and several aspects could each be added to `dyn`.
   Each addition needs the rules above, and hidden types shared by several fields would still be missing.
2. **Existentials only in the kernel.** `dyn` and function types would be explained by them, with no surface syntax. This
   is a possible first step, and it answers GAP-DECLARATIONS-008 without new syntax.
3. **Hidden parameters on declarations,** `struct Job hides<T: Send> { .. }`, as in Haskell and OCaml constructors. Every
   use needs a declaration, and type inference has less to do.

## Open questions

1. Is there a surface form, and is it a type (`exists<..>`), a kind of struct, or both?
2. How is opening written? Candidates are a block as above, a pattern in `match` and `let`, and a method call that opens
   by itself.
3. Can the hidden parameter be a row, a label or an aspect? A brand can (section 1); an anchor cannot be hidden, since a
   reference that borrows from an unknown place could not be checked.
4. Can an aspect be implemented for an existential type (GAP-DECLARATIONS-008)? `extend exists<T: Shape> T: Shape` is the
   obvious candidate, and it must not conflict with `extend<T: Shape> T: ..`.
5. Which methods can be called through evidence? Keeping methods that are generic only over rows needs one compiled entry
   for all rows.
6. Does a negative bound on a hidden type mean what it means elsewhere, when a package that is compiled later can add
   implementations (RFC-0276)?
7. Does `exists<T: A> T` in a field always mean a pointer, or does the author say where the value is stored?

## Decision

**Outcome:** *(pending)*
