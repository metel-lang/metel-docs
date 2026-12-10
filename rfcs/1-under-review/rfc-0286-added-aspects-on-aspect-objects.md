---
id: rfc-0286
title: "Added Aspects on Aspect Objects"
date: '2026-12-10'
status: under-review
bucket: core
updated: '2026-12-10'
tracking: 'https://github.com/metel-lang/metel-core/issues/2441'
---

> **Status — under review (2026-12-10).** Open questions decided with the language owner

## Summary

An aspect object may add aspects after its principal aspect with `+`:

```metel
fun audit(job: &dyn Run + Audited) { job.run(); }                 // a marker aspect
fun twice<..Args, Ret>(f: dyn Call<Args, Ret> + Copy, a: .{ Args }) -> Ret {
    let g := f;                                                      // the object is `Copy`
    g.call(a)
}
```

This RFC states what such a type is: which aspects may be added, its identity, which values are erased to it, which
bounds it satisfies, how it is copied, and how it widens. The rules are the ones a future existential `Dynamic<B>`
(RFC-0274, RFC-0237) would give for the same bounds, so that `dyn P + A…` can later be read as `Dynamic<P + A…>`
without any program changing meaning.

RFC-0008 section 9 decided the shape on 2026-08-25 and it was never specified. RFC-0232 rule 9 admitted `+ Copy` on a
callable object and left identity, borrowing and ownership unstated. This RFC replaces RFC-0266, which specified
markers alone and was set aside.

---

## Motivation

1. **`+` has no rules.** The grammar accepts `dyn A + B` (`DynType → "dyn" NamedType ("+" NamedType)*`), and
   `spec.declarations.aspects.dyn-aspect` has no rule for it. The compiler accepts only `+ Copy` on a callable object
   and rejects every other addition (`T0025`).
2. **The spec contradicts RFC-0232 over a row parameter.** `spec.functions.callable-types.legality-3` says a callable
   object over a row parameter is never `Copy` and cannot add `+ Copy`. Rule 9 says any callable object may.
3. **Identity is unstated.** `spec.declarations.aspects.dyn-aspect.legality-1` identifies an object by its aspect and
   type arguments, which does not distinguish `dyn Call<A, R> + Copy` from `dyn Call<A, R>`. Widening (rule 6) needs
   them to be two types.
4. **`&` is ambiguous.** Rule 9 says only a `Copy` value coerces to the object. The compiler requires `Copy` of a closure
   stored as `&copy fun(T): U`, and not of a user callable stored the same way.
5. **Ownership in generic bodies.** Nothing said that an object is `Copy` exactly when it adds `Copy`, so the move
   checker treated every object as undecided (`T0047`, metel-core#2370).
6. **Erasure loses user guarantees.** A zero-method aspect works as a generic bound and is lost when its value is
   erased.
7. **A general existential is coming.** RFC-0274 gives one set of rules for hidden types, and RFC-0237 would let a library
   declare `Dynamic<B> := exists<T: B> T`. If `dyn` objects get their own rules now, those rules must already agree, or
   introducing `Dynamic` would change what existing programs mean.

---

## Proposal

### 1. Syntax

`dyn P + A1 + … + An` is one aspect object type. A `+` after a `dyn` type always continues that type:
`&dyn P + A` is a shared reference to `dyn P + A`, the same type as `&(dyn P + A)`. In every other position `+` keeps
its meaning; a type has no other use for it.

### 2. What may be added

The aspects of an object type are its **principal** and its **additions**.

- The **principal** is the aspect named first that is not a marker. An object type has at most one. An object of
  markers alone, such as `dyn Mark`, has none and dispatches nothing, as today.
- A **marker aspect** is an object-safe aspect that declares no method and no associated type, and whose required
  super-aspects, transitively, are all markers. The property is read from the declaration; there is no keyword and no
  fixed list. Any number of markers may be added.
- **`Copy`** may be added once, to any object type. It is not a marker: `Copy` requires `Clone`, whose method returns
  `Self`. It is admitted as the one addition that carries evidence (section 8).

Any other addition is an error: an aspect with methods beside the principal (RFC-0008 section 9), an aspect that is
not object-safe, or a type that is not an aspect.

### 3. Identity

An aspect object type is identified by its principal, with its type arguments, and by the **set** of its additions, each
by declaration and type arguments (RFC-0228). Order and repetition do not matter: `dyn Run + A + B` and
`dyn Run + B + A + A` are one type. An import alias does not change the identity, and which aspect is the principal is
decided by section 2, never by position.

A callable object over a written row is the written function type of that row (RFC-0232 rule 1). With `Copy` added it
is the `copy` form of that type.

### 4. Coercion

A value of type `T` is erased to `dyn P + A…` only when `T` implements `P` and satisfies every addition under the
ordinary rules, including conditional and negative implementations. The same holds behind `&` and `&var`: `&T` coerces
to `&dyn P + A…` only when `T` does. An addition states a fact about the hidden value, not about the pointer to it. The
error for a missing addition names it.

Evidence is selected where the value is erased and never again (RFC-0274 section 2).

### 5. Bounds

An object of type `dyn P + A…` satisfies a bound on `P`, on each addition, and on their super-aspects, subject to the
rules for erased interfaces. It satisfies no bound on an aspect it does not name, even when the hidden type implements
it. An aspect object type is never an `extend` target.

### 6. `Copy`, `Clone` and ownership

An object that adds `Copy` is `Copy` and `Clone`. Copying or cloning it copies the hidden value through the evidence
retained at erasure, never only the pointer; for a callable, copies of owned mutable captures hold independent state
(RFC-0232 design resolution 1). An object that does not add `Copy` is neither `Copy` nor `Clone` (RFC-0008).

Both answers are decided wherever the object appears, in a generic body and as an argument of a type whose ownership
is derived (`derives Copy(T)`), so the ownership of an object type is never undecided (RFC-0224).

### 7. Widening

An object widens by forgetting additions. The principal and its type arguments do not change, nor does the value:

| From | To | |
|---|---|---|
| `dyn P + A + B` | `dyn P + A`, `dyn P` | allowed |
| `&dyn P + A` | `&dyn P` | allowed |
| `&var dyn P + A` | `&var dyn P` | rejected |
| `dyn P` | `dyn P + A` | rejected |

An exclusive reference is invariant in its additions: a holder of `&var dyn P` may assign any `P` object through it, so
widening would let a value without `A` be stored where the owner still reads `dyn P + A`. This narrows RFC-0008 section
9, which called forgetting a marker always safe, to owned and shared positions.

Under a type constructor, `spec.functions.callable-types.legality-6` decides for callables, and the additions of other
objects match exactly. Callable objects also upcast their principal (RFC-0232 rule 6), together with forgetting
additions, over a row parameter exactly as over a written row. Upcasting the principal of any other object is not proposed here. Nothing adds an addition implicitly, and
there is no downcast.

### 8. Representation

A marker contributes nothing at run time: `dyn P + M` is represented as `dyn P`. `Copy` contributes how to copy the
hidden value, kept apart from the principal's methods, so forgetting `Copy` or a marker never changes the representation.
Whether the two share one table is not visible to a program.

### 9. A future `Dynamic<B>`

RFC-0274 describes `dyn A` as `exists<T: A> T`, and RFC-0237 would let a library write
`type Dynamic<B: Aspect> := exists<T: B> T` once an aspect, or a sum of aspects, can be a type argument. This RFC keeps
the rules of `dyn` within what that type would give, so that `dyn P + A…` can be defined as `Dynamic<P + A…>`:

| `dyn` rule here | `Dynamic` / RFC-0274 |
|---|---|
| Identity by principal and the set of additions (section 3) | equality up to the order of bounds (RFC-0274 section 1) |
| Coercion checks every aspect, evidence chosen once (section 4) | packing (RFC-0274 section 2) |
| Bounds named and their super-aspects only (section 5) | opening gives exactly the retained facts |
| `Copy` copies the hidden value (section 6) | RFC-0274 section 4 |
| Forgetting additions, owned and shared, never through `&var` (section 7) | dropping a bound (RFC-0274 section 6) |

Three points need care, and this RFC fixes them now:

1. **A borrowed object is not a borrowed `Dynamic`.** `&dyn P + A` is `exists<T: P + A> &T`: a borrow of one value of a
   hidden type. `&Dynamic<P + A>` would be a borrow of a *slot* that holds some value of that kind, a different type
   (RFC-0274 section 5). `&dyn` and `&var dyn` keep the first meaning when `Dynamic` arrives, and the borrowed forms
   of `Dynamic` need their own spelling. The invariance of section 7 and RFC-0232 rule 10 hold for both readings.
2. **Restrictions are only lifted.** `Dynamic<B>` may allow what `dyn` does not: two aspects with methods, or an added
   aspect that is neither a marker nor `Copy`. Every type this RFC admits keeps its meaning under that extension, and
   no rule here depends on the spelling `dyn` or on the position of the principal.
3. **Evidence is per aspect.** Coercion selects evidence for each aspect separately (section 4), and section 8 keeps
   `Copy` apart from the principal, so a later object with several aspects with methods needs no change to the objects
   that exist now.

What `Dynamic` itself is, how a sum of aspects is passed as an argument, and how a value is opened, stay with RFC-0274
and RFC-0237.

---

## Specification changes

- `declarations/aspects/dyn-aspect.md`: a new section, *Added aspects*, with sections 1 to 8; legality-1 gains the
  identity of section 3.
- `functions/callable-types.md`: legality-3 drops its last sentence; legality-7 refers to the new section for `+ Copy`
  and keeps what is specific to callables; legality-6 states the widening of section 7 for objects over a row
  parameter as well as over a written row.
- `ownership/copy.md`: an aspect object is `Copy` exactly when it adds `Copy`.

---

## Interactions

- **RFC-0008** (implemented). Section 9's resolution is specified here, with forgetting narrowed to owned and shared
  positions. Section 2's "an object is never `Copy`" holds for objects that do not add `Copy`.
- **RFC-0232** (integrated). Rule 9 becomes the callable case of sections 2, 4 and 6; rule 6 is the callable case of
  section 7 with upcasting kept. Rule 10 is unchanged.
- **RFC-0266** (set aside). Replaced by this RFC, which adds `Copy`, borrowing and the `Dynamic` constraints.
- **RFC-0274** (draft) and **RFC-0237** (draft). Section 9.
- **RFC-0104.** Composition of aspects with methods stays there.
- **RFC-0080.** `Send` and `Sync` are markers under section 2 when they exist.
- **RFC-0206, RFC-0213, RFC-0224.** Section 6.
- **RFC-0228.** Additions with type arguments are identified by instantiation.

---

## Non-goals

- Two aspects with methods in one object.
- Upcasting the principal of an object other than a callable.
- Deriving markers automatically (RFC-0096).
- Defining `Dynamic`, aspect sums as arguments, or opening.

---

## Alternatives considered

1. **`Copy` on callable objects only**, as RFC-0232 rule 9 says today. Smaller, but leaves `dyn Shape + Copy`
   inexpressible while `exists<T: Shape + Copy> T` is, so `Dynamic` would admit types `dyn` refuses for no reason of
   representation.
2. **Exempt values behind `&` from additions.** Copying `&dyn P + Copy` copies only the reference. Rejected: the type
   would state a false fact about the hidden value, and it would differ from `exists<T: P + Copy> &T`.
3. **Additions invariant everywhere.** Simpler, but contradicts RFC-0232 rule 6 and RFC-0274 section 6.
4. **A `marker` keyword on aspects.** Explicit, and stops a later method from silently changing which objects are well
   formed. RFC-0008 section 9 chose the mechanical rule, and adding a method already breaks every implementor.
5. **Wait for `Dynamic`.** Leaves `+` unspecified, and `+ Copy` contradictory, until RFC-0274 and RFC-0237 land.

| Language | Composition | Restriction |
|---|---|---|
| Rust | `dyn Trait + Send` | one trait with methods; the rest are auto traits; no `Copy` |
| Swift | `any P & Q` | any protocols, one witness table each |
| Go | interface embedding | declares a new interface |

---

## Compatibility

One accepted program changes. A user type that implements `Call` and is not `Copy` could be stored as
`&copy fun(T): U`; under section 4 it is an error (`T0012`), as a closure that is not `Copy` already is. The fix is to
drop `copy` from the type, or to make the type `Copy`. No other accepted program changes meaning: objects without
additions, and callable objects over a written row, keep their types and conversions.

Programs rejected today become accepted: markers after a principal, `+ Copy` on any object, `+ Copy` over a row
parameter, and widening by forgetting `Copy` or upcasting over a row parameter (metel-core#2440).

---

## Design resolutions

1. **Additions behind `&`. Decided.** A value behind `&` or `&var` satisfies every addition (section 4). The type
   states a fact about the hidden value, as `exists<T: P + A> &T` does. Alternative 2 is rejected.
2. **`Copy` on every object. Decided.** `Copy` may be added to any object type, not only a callable (section 2). Every
   erased value retains how to copy it when its object adds `Copy`. Alternative 1 is rejected.
3. **Objects of markers alone. Decided.** Kept: `dyn Mark` is accepted today, and it is `exists<T: Mark> T`.
4. **Upcasting over a row parameter. Decided.** RFC-0232 rule 6 already allows it; the compiler's rejection is an
   implementation gap (metel-core#2440), not a design question. Section 7 states it.

---

## Decision

**Outcome:** *(pending)*
